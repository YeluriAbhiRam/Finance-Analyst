"""
Phase 1 retrieval smoke test.

Runs the same query against:
1. Dense retrieval (Qdrant)
2. Sparse retrieval (BM25)

Usage:
    python notebooks/test_retrieval.py
    python notebooks/test_retrieval.py --top-k 3
    python notebooks/test_retrieval.py --query "inventory provision fiscal 2024"
"""

from __future__ import annotations

import argparse
import json
import pickle
import re
import sys
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
from qdrant_client import QdrantClient
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

# Ensure local secrets in .env (HF_TOKEN, OpenAI keys, etc.) are available.
load_dotenv(PROJECT_ROOT / ".env")

try:
    from config.settings import (
        AZURE_EMBED_DEPLOYMENT,
        AZURE_OPENAI_API_KEY,
        AZURE_OPENAI_API_VERSION,
        AZURE_OPENAI_ENDPOINT,
        EMBEDDING_MODEL,
        INDEX_DIR,
        QDRANT_COLLECTION_NAME,
        QDRANT_PATH,
        USE_OPENAI_EMBEDDINGS,
    )
except ImportError as exc:
    raise RuntimeError("Could not import config.settings.") from exc

try:
    from langchain_huggingface import HuggingFaceEmbeddings
    from langchain_openai import AzureOpenAIEmbeddings
except ImportError as exc:
    raise RuntimeError(
        "Missing embedding dependencies. Install requirements first."
    ) from exc


DEFAULT_QUERY = (
    "What were the provisions for inventory and excess inventory "
    "obligations in fiscal year 2024?"
)
EXPECTED_CHUNK_ID = "336482ce-d69b-5144-ac29-b88f052d2b8c"


def tokenize(text: str) -> List[str]:
    """Match ingestion BM25 tokenization logic."""
    cleaned = re.sub(r"[^\w\s\-]", " ", text.lower())
    return [tok for tok in cleaned.split() if len(tok) > 1]


def build_embedder():
    """Build the same family of embedding model used during ingestion."""
    if USE_OPENAI_EMBEDDINGS:
        if not AZURE_OPENAI_API_KEY or not AZURE_OPENAI_ENDPOINT:
            raise RuntimeError(
                "AZURE_OPENAI_API_KEY and AZURE_OPENAI_ENDPOINT must be set in .env "
                "when USE_OPENAI_EMBEDDINGS=true."
            )
        return AzureOpenAIEmbeddings(
            azure_deployment=AZURE_EMBED_DEPLOYMENT,
            azure_endpoint=AZURE_OPENAI_ENDPOINT,
            api_key=AZURE_OPENAI_API_KEY,
            api_version=AZURE_OPENAI_API_VERSION,
        )

    return HuggingFaceEmbeddings(
        model_name=EMBEDDING_MODEL,
        model_kwargs={"device": "cpu"},
        encode_kwargs={"normalize_embeddings": True, "batch_size": 32},
    )


def dense_search(query: str, top_k: int) -> List[Tuple[str, float, str]]:
    """
    Return list of (chunk_id, score, text_excerpt) from Qdrant.
    """
    embedder = build_embedder()
    query_vec = embedder.embed_query(query)

    client = QdrantClient(path=QDRANT_PATH)
    if hasattr(client, "query_points"):
        response = client.query_points(
            collection_name=QDRANT_COLLECTION_NAME,
            query=query_vec,
            limit=top_k,
            with_payload=True,
        )
        hits = response.points
    else:
        hits = client.search(
            collection_name=QDRANT_COLLECTION_NAME,
            query_vector=query_vec,
            limit=top_k,
            with_payload=True,
        )

    results: List[Tuple[str, float, str]] = []
    for hit in hits:
        payload = hit.payload or {}
        chunk_id = str(hit.id)
        text = str(payload.get("text", ""))
        results.append((chunk_id, float(hit.score), text[:300].replace("\n", " ")))
    return results


def dense_expected_rank(query: str, expected_chunk_id: str) -> int | None:
    """Return 1-based rank of expected chunk across all dense results, else None."""
    embedder = build_embedder()
    query_vec = embedder.embed_query(query)
    client = QdrantClient(path=QDRANT_PATH)
    total_points = client.count(collection_name=QDRANT_COLLECTION_NAME, exact=True).count

    if hasattr(client, "query_points"):
        response = client.query_points(
            collection_name=QDRANT_COLLECTION_NAME,
            query=query_vec,
            limit=total_points,
            with_payload=False,
        )
        hits = response.points
    else:
        hits = client.search(
            collection_name=QDRANT_COLLECTION_NAME,
            query_vector=query_vec,
            limit=total_points,
            with_payload=False,
        )

    for idx, hit in enumerate(hits, start=1):
        if str(hit.id) == expected_chunk_id:
            return idx
    return None


def dense_ranked_ids(query: str) -> List[str]:
    """Return all chunk IDs ranked by dense score (best to worst)."""
    embedder = build_embedder()
    query_vec = embedder.embed_query(query)
    client = QdrantClient(path=QDRANT_PATH)
    total_points = client.count(collection_name=QDRANT_COLLECTION_NAME, exact=True).count

    if hasattr(client, "query_points"):
        response = client.query_points(
            collection_name=QDRANT_COLLECTION_NAME,
            query=query_vec,
            limit=total_points,
            with_payload=False,
        )
        hits = response.points
    else:
        hits = client.search(
            collection_name=QDRANT_COLLECTION_NAME,
            query_vector=query_vec,
            limit=total_points,
            with_payload=False,
        )
    return [str(hit.id) for hit in hits]


def bm25_search(query: str, top_k: int) -> List[Tuple[str, float, str]]:
    """
    Return list of (chunk_id, score, text_excerpt) from BM25 index.
    """
    bm25_index_path = Path(INDEX_DIR) / "bm25_index.pkl"
    bm25_corpus_path = Path(INDEX_DIR) / "bm25_corpus.json"

    if not bm25_index_path.exists() or not bm25_corpus_path.exists():
        raise FileNotFoundError(
            "BM25 index files not found. Run ingestion first to build them."
        )

    with bm25_index_path.open("rb") as fh:
        data = pickle.load(fh)

    with bm25_corpus_path.open("r", encoding="utf-8") as fh:
        corpus = json.load(fh)

    bm25 = data["bm25"]
    chunk_ids = data["chunk_ids"]
    scores = bm25.get_scores(tokenize(query))

    top_indices = np.argsort(scores)[::-1][:top_k]
    results: List[Tuple[str, float, str]] = []
    for idx in top_indices:
        chunk_id = str(chunk_ids[int(idx)])
        text = str(corpus.get(chunk_id, ""))
        score = float(scores[int(idx)])
        results.append((chunk_id, score, text[:300].replace("\n", " ")))
    return results


def bm25_expected_rank(query: str, expected_chunk_id: str) -> int | None:
    """Return 1-based rank of expected chunk across all BM25 results, else None."""
    bm25, chunk_ids, _ = load_bm25_artifacts()
    scores = bm25.get_scores(tokenize(query))
    ranked_indices = np.argsort(scores)[::-1]

    for rank, idx in enumerate(ranked_indices, start=1):
        if str(chunk_ids[int(idx)]) == expected_chunk_id:
            return rank
    return None


def bm25_ranked_ids(query: str) -> List[str]:
    """Return all chunk IDs ranked by BM25 score (best to worst)."""
    bm25, chunk_ids, _ = load_bm25_artifacts()
    scores = bm25.get_scores(tokenize(query))
    ranked_indices = np.argsort(scores)[::-1]
    return [str(chunk_ids[int(idx)]) for idx in ranked_indices]


def rrf_expected_rank_global(query: str, expected_chunk_id: str, rrf_k: int = 60) -> int | None:
    """Return global 1-based RRF rank of expected chunk using full dense+sparse rankings."""
    dense_ids = dense_ranked_ids(query)
    sparse_ids = bm25_ranked_ids(query)

    dense_rank_map = {cid: i for i, cid in enumerate(dense_ids, start=1)}
    sparse_rank_map = {cid: i for i, cid in enumerate(sparse_ids, start=1)}

    all_ids = set(dense_rank_map.keys()) | set(sparse_rank_map.keys())
    fused = []
    for cid in all_ids:
        score = 0.0
        if cid in dense_rank_map:
            score += 1.0 / (rrf_k + dense_rank_map[cid])
        if cid in sparse_rank_map:
            score += 1.0 / (rrf_k + sparse_rank_map[cid])
        fused.append((cid, score))
    fused.sort(key=lambda x: x[1], reverse=True)

    for rank, (cid, _) in enumerate(fused, start=1):
        if cid == expected_chunk_id:
            return rank
    return None


def load_bm25_artifacts() -> Tuple[object, List[str], dict]:
    bm25_index_path = Path(INDEX_DIR) / "bm25_index.pkl"
    bm25_corpus_path = Path(INDEX_DIR) / "bm25_corpus.json"

    if not bm25_index_path.exists() or not bm25_corpus_path.exists():
        raise FileNotFoundError(
            "BM25 index files not found. Run ingestion first to build them."
        )

    with bm25_index_path.open("rb") as fh:
        data = pickle.load(fh)

    with bm25_corpus_path.open("r", encoding="utf-8") as fh:
        corpus = json.load(fh)

    return data["bm25"], data["chunk_ids"], corpus


def print_results(title: str, results: List[Tuple[str, float, str]]) -> None:
    print(f"\n=== {title} ===")
    for rank, (chunk_id, score, excerpt) in enumerate(results, start=1):
        print(f"{rank}. score={score:.4f} | chunk_id={chunk_id}")
        print(f"   excerpt: {excerpt}")


def rrf_fuse(
    dense_results: List[Tuple[str, float, str]],
    sparse_results: List[Tuple[str, float, str]],
    top_k: int,
    rrf_k: int = 60,
) -> List[Tuple[str, float, str]]:
    """
    Fuse dense and sparse rankings with Reciprocal Rank Fusion.

    score(doc) = sum(1 / (rrf_k + rank_i(doc))) over each retriever i
    """
    dense_rank_map: Dict[str, int] = {
        chunk_id: rank for rank, (chunk_id, _, _) in enumerate(dense_results, start=1)
    }
    sparse_rank_map: Dict[str, int] = {
        chunk_id: rank for rank, (chunk_id, _, _) in enumerate(sparse_results, start=1)
    }

    excerpt_map: Dict[str, str] = {}
    for chunk_id, _, excerpt in dense_results:
        excerpt_map[chunk_id] = excerpt
    for chunk_id, _, excerpt in sparse_results:
        if chunk_id not in excerpt_map:
            excerpt_map[chunk_id] = excerpt

    all_chunk_ids = set(dense_rank_map.keys()) | set(sparse_rank_map.keys())
    fused: List[Tuple[str, float, str]] = []
    for chunk_id in all_chunk_ids:
        score = 0.0
        if chunk_id in dense_rank_map:
            score += 1.0 / (rrf_k + dense_rank_map[chunk_id])
        if chunk_id in sparse_rank_map:
            score += 1.0 / (rrf_k + sparse_rank_map[chunk_id])
        fused.append((chunk_id, score, excerpt_map.get(chunk_id, "")))

    fused.sort(key=lambda x: x[1], reverse=True)
    return fused[:top_k]


def contains_expected(results: List[Tuple[str, float, str]], expected_id: str) -> bool:
    return any(chunk_id == expected_id for chunk_id, _, _ in results)


def main() -> None:
    parser = argparse.ArgumentParser(description="Phase 1 retrieval smoke test")
    parser.add_argument("--query", default=DEFAULT_QUERY, help="Query to test")
    parser.add_argument("--top-k", type=int, default=3, help="Top K results per retriever")
    parser.add_argument(
        "--expected-chunk-id",
        default=EXPECTED_CHUNK_ID,
        help="Expected chunk ID to validate against retrieval results",
    )
    args = parser.parse_args()

    print("Phase 1 Retrieval Smoke Test")
    print(f"Query: {args.query}")
    print(f"Expected chunk ID: {args.expected_chunk_id}")

    dense_results = dense_search(args.query, args.top_k)
    bm25_results = bm25_search(args.query, args.top_k)
    rrf_results = rrf_fuse(dense_results, bm25_results, top_k=args.top_k)
    _, _, bm25_corpus = load_bm25_artifacts()
    dense_rank = dense_expected_rank(args.query, args.expected_chunk_id)
    sparse_rank = bm25_expected_rank(args.query, args.expected_chunk_id)

    client = QdrantClient(path=QDRANT_PATH)
    qdrant_probe = client.retrieve(
        collection_name=QDRANT_COLLECTION_NAME,
        ids=[args.expected_chunk_id],
        with_payload=False,
        with_vectors=False,
    )
    exists_in_qdrant = len(qdrant_probe) > 0
    exists_in_bm25 = args.expected_chunk_id in bm25_corpus

    print_results("Dense (Qdrant)", dense_results)
    print_results("Sparse (BM25)", bm25_results)
    print_results("Hybrid (RRF)", rrf_results)

    dense_hit = contains_expected(dense_results, args.expected_chunk_id)
    bm25_hit = contains_expected(bm25_results, args.expected_chunk_id)

    print("\n=== Validation ===")
    print(f"Expected chunk exists in Qdrant: {exists_in_qdrant}")
    print(f"Expected chunk exists in BM25 corpus: {exists_in_bm25}")
    print(f"Dense hit expected chunk: {dense_hit}")
    print(f"BM25 hit expected chunk: {bm25_hit}")
    print(f"Dense expected chunk global rank: {dense_rank}")
    print(f"BM25 expected chunk global rank: {sparse_rank}")

    if dense_hit and bm25_hit:
        print("Result: both dense and sparse retrieval hit the expected chunk.")
    elif dense_hit or bm25_hit:
        print("Result: only one retriever hit the expected chunk (hybrid signal validated).")
    else:
        print("Result: expected chunk not in top-k for either retriever; try larger top-k.")


if __name__ == "__main__":
    main()
