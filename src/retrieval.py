"""
src/retrieval.py
================
Multi-Agent Corrective RAG Platform — Phase 2
Hybrid Retrieval Layer: Dense + Sparse → RRF → Cross-Encoder Reranking

Architecture Overview:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
 Query
   │
   ├─── async _get_dense_results() ────────────────────────────▶ Top-K dense hits
   │         QdrantClient.query_points (HNSW ANN)
   │         [executor thread — non-blocking]
   │
   ├─── async _get_sparse_results() ───────────────────────────▶ Top-K sparse hits
   │         BM25Okapi.get_scores  (term-frequency lexical)
   │         [executor thread — non-blocking]
   │
   ▼   [asyncio.gather — runs both concurrently]
 Reciprocal Rank Fusion  (_reciprocal_rank_fusion, k=60)
   │  Merges two ranked lists into one without caring about score scales
   │
   ▼
 Cross-Encoder Reranking  (_rerank_with_cross_encoder)
   │  Re-scores top-N RRF candidates via full (query ⊕ document) attention
   │
   ▼
 List[RetrievedChunk]  — final answer for the orchestrating agent
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Mathematical Intuitions:
────────────────────────
Reciprocal Rank Fusion (Cormack et al., 2009):

    RRF_score(d) = Σ_{r ∈ retrievers}  1 / (k + rank_r(d))

  • k = 60  is the "dampening constant".  At k=60, rank 1 contributes
    1/61 ≈ 0.016, while rank 100 contributes 1/160 ≈ 0.006.  The small
    dynamic range (≈3×) makes the fused ranking robust against one
    retriever being confidently wrong.
  • Because we divide by *rank* (not raw score), RRF is scale-invariant:
    Qdrant cosine similarities (−1 to 1) and BM25 term frequencies
    (unbounded) are treated uniformly without normalisation.
  • Empirically outperforms weighted-score fusion on BEIR benchmarks,
    especially when retrievers have complementary error modes.

Cross-Encoder Reranking:

  Bi-encoders (e.g., BAAI/bge-large-en-v1.5) embed query and document
  *independently*:

      score(q, d) = cos( E(q), E(d) )

  This is O(1) per candidate after offline indexing, but the independent
  encoding cannot capture query-document interactions (coreference,
  negation, syntactic dependencies).

  A cross-encoder feeds the *concatenation* to a transformer:

      score(q, d) = FFN( Transformer([CLS] q [SEP] d [SEP]) )

  Every attention head sees both q and d simultaneously, enabling
  fine-grained relevance reasoning.  The trade-off: O(N) forward passes,
  making it feasible only on a small shortlist.  The canonical pipeline
  is therefore: cheap bi-encoder ANN → merge with sparse BM25 via RRF
  → expensive cross-encoder on top-N.  This gives recall of ANN at the
  precision of cross-encoder, at a fraction of naive cross-encoder cost.
"""

# ─── Standard Library ─────────────────────────────────────────────────────────
import asyncio
import functools
import json
import logging
import pickle
import re
from collections import defaultdict, deque
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

# ─── Third-Party ──────────────────────────────────────────────────────────────
import numpy as np
from dotenv import load_dotenv
from qdrant_client import QdrantClient
from qdrant_client.models import FieldCondition, Filter, MatchValue
from rank_bm25 import BM25Okapi

# sentence-transformers / CrossEncoder are imported lazily inside HybridRetriever
# when EMBEDDING_PROVIDER / RERANKER_PROVIDER select local models. This keeps the
# Hugging Face Spaces (Voyage + Qdrant Cloud) image free of torch.

# ─────────────────────────────────────────────────────────────────────────────
# 0.  Bootstrap
# ─────────────────────────────────────────────────────────────────────────────

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    datefmt="%Y-%m-%dT%H:%M:%S",
)
logger = logging.getLogger("rag.retrieval")

# ─────────────────────────────────────────────────────────────────────────────
# 1.  Configuration
# ─────────────────────────────────────────────────────────────────────────────

try:
    from config.settings import (
        AZURE_EMBED_DEPLOYMENT,
        AZURE_OPENAI_API_KEY,
        AZURE_OPENAI_API_VERSION,
        AZURE_OPENAI_ENDPOINT,
        EMBEDDING_PROVIDER,
        EMBEDDING_MODEL,
        INDEX_DIR,
        PROCESSED_DATA_DIR,
        QDRANT_API_KEY,
        QDRANT_COLLECTION_NAME,
        QDRANT_PATH,
        QDRANT_URL,
        RERANKER_PROVIDER,
        RETRIEVAL_MODE,
        USE_OPENAI_EMBEDDINGS,
        VOYAGE_API_KEY,
        VOYAGE_EMBED_MODEL,
        VOYAGE_RERANK_MODEL,
    )
except ImportError:
    logger.warning("config.settings not found — using hardcoded defaults.")
    AZURE_EMBED_DEPLOYMENT = ""
    AZURE_OPENAI_API_KEY = ""
    AZURE_OPENAI_API_VERSION = "2024-12-01-preview"
    AZURE_OPENAI_ENDPOINT = ""
    EMBEDDING_PROVIDER = "huggingface"
    EMBEDDING_MODEL = "BAAI/bge-large-en-v1.5"
    INDEX_DIR = Path("data/index")
    PROCESSED_DATA_DIR = Path("data/processed")
    QDRANT_API_KEY = ""
    QDRANT_PATH = "data/qdrant_local"
    QDRANT_COLLECTION_NAME = "sec_10k_filings"
    QDRANT_URL = ""
    RERANKER_PROVIDER = "local"
    RETRIEVAL_MODE = "hybrid"
    USE_OPENAI_EMBEDDINGS = False
    VOYAGE_API_KEY = ""
    VOYAGE_EMBED_MODEL = "voyage-finance-2"
    VOYAGE_RERANK_MODEL = "rerank-2.5"

# BGE retrieval models expect this instruction prepended to *query* strings.
# Documents are encoded without it during ingestion, so only queries need it.
_BGE_QUERY_INSTRUCTION = "Represent this sentence for searching relevant passages: "

# Default cross-encoder model — optimised for passage reranking.
_DEFAULT_RERANKER = "BAAI/bge-reranker-base"

# ─────────────────────────────────────────────────────────────────────────────
# 2.  Data Model
# ─────────────────────────────────────────────────────────────────────────────


@dataclass
class RetrievedChunk:
    """
    A single retrieved document passage with provenance and scoring metadata.

    Attributes:
        chunk_id        Stable UUID v4 that matches the Qdrant point ID and the
                        BM25 corpus key.
        text            Full text of the passage as stored during ingestion.
        metadata        Structured metadata dict (company_ticker, fiscal_year,
                        section_name, etc.) copied from the Qdrant payload.
        dense_score     Cosine similarity from Qdrant HNSW search (None if the
                        chunk was only retrieved by BM25).
        sparse_score    BM25Okapi score (None if only retrieved by dense).
        rrf_score       Fused Reciprocal Rank Fusion score.
        rerank_score    Cross-encoder relevance score; higher is more relevant.
    """

    chunk_id: str
    text: str
    metadata: Dict[str, Any]
    dense_score: Optional[float] = field(default=None, repr=False)
    sparse_score: Optional[float] = field(default=None, repr=False)
    rrf_score: Optional[float] = field(default=None, repr=False)
    rerank_score: Optional[float] = field(default=None, repr=False)

    def __repr__(self) -> str:
        excerpt = self.text[:80].replace("\n", " ")
        return (
            f"RetrievedChunk(id={self.chunk_id!r}, "
            f"rerank={self.rerank_score:.4f}, "
            f"excerpt={excerpt!r})"
        )


# ─────────────────────────────────────────────────────────────────────────────
# 3.  HybridRetriever
# ─────────────────────────────────────────────────────────────────────────────


class HybridRetriever:
    """
    Production-grade hybrid retriever combining dense ANN, BM25, RRF, and
    cross-encoder reranking for SEC 10-K financial document retrieval.

    Initialisation loads all retrieval artefacts exactly once:
      • Qdrant client (local file-based, no Docker)
      • BM25 index (pre-built during Phase 1 ingestion)
      • Chunk metadata map (from processed JSON files — used for BM25 filtering)
      • Dense query encoder (BAAI/bge-large-en-v1.5, CPU inference)
      • Cross-encoder reranker (BAAI/bge-reranker-base, CPU inference)

    All I/O-bound operations run in a ThreadPoolExecutor so the async event
    loop is never blocked, enabling concurrent dense + sparse retrieval via
    asyncio.gather().

    Usage (sync context):
        retriever = HybridRetriever()
        results = asyncio.run(retriever.retrieve(
            query="inventory provisions fiscal 2024",
            filters={"company_ticker": "NVDA", "fiscal_year": "2024"},
        ))

    Usage (async context):
        async def main():
            retriever = HybridRetriever()
            results = await retriever.retrieve(query=..., filters=...)

    Args:
        qdrant_path         On-disk path to the Qdrant persistence directory.
        collection_name     Name of the Qdrant collection to query.
        embedding_model     HuggingFace model ID for dense query encoding.
                            Must match the model used during ingestion.
        reranker_model      HuggingFace model ID for cross-encoder reranking.
        bm25_index_path     Path to the pickled BM25 artefacts file.
                            Defaults to INDEX_DIR / "bm25_index.pkl".
        bm25_corpus_path    Path to the BM25 corpus JSON (chunk_id → text).
                            Defaults to INDEX_DIR / "bm25_corpus.json".
        processed_data_dir  Directory with per-year chunk JSON files used to
                            build the chunk_id → metadata lookup map.
        rrf_k               Dampening constant for Reciprocal Rank Fusion.
                            Standard value is 60 (Cormack et al., 2009).
        executor_workers    Number of threads for async executor. 2 is enough
                            since dense and sparse retrieval are the only two
                            concurrent tasks.
    """

    def __init__(
        self,
        qdrant_path: str = QDRANT_PATH,
        collection_name: str = QDRANT_COLLECTION_NAME,
        embedding_model: str = EMBEDDING_MODEL,
        reranker_model: str = _DEFAULT_RERANKER,
        bm25_index_path: Optional[Path] = None,
        bm25_corpus_path: Optional[Path] = None,
        processed_data_dir: Optional[Path] = None,
        rrf_k: int = 60,
        executor_workers: int = 2,
    ) -> None:
        self._collection_name = collection_name
        self._rrf_k = rrf_k
        self._executor = ThreadPoolExecutor(
            max_workers=executor_workers,
            thread_name_prefix="retriever",
        )

        # Resolve index / data paths
        bm25_index_path = bm25_index_path or (Path(INDEX_DIR) / "bm25_index.pkl")
        bm25_corpus_path = bm25_corpus_path or (Path(INDEX_DIR) / "bm25_corpus.json")
        processed_data_dir = processed_data_dir or Path(PROCESSED_DATA_DIR)

        # ── 3a: Qdrant client ─────────────────────────────────────────────────
        if QDRANT_URL:
            if not QDRANT_API_KEY:
                raise RuntimeError(
                    "QDRANT_URL is set but QDRANT_API_KEY is missing from .env."
                )
            logger.info("Connecting to Qdrant Cloud at '%s'", QDRANT_URL)
            self._qdrant = QdrantClient(url=QDRANT_URL, api_key=QDRANT_API_KEY)
        else:
            logger.info("Connecting to local Qdrant at '%s'", qdrant_path)
            self._qdrant = QdrantClient(path=qdrant_path)
        logger.info(
            "Qdrant ready — collection '%s' has %d points",
            collection_name,
            self._qdrant.count(collection_name=collection_name, exact=True).count,
        )

        # ── 3b/3c: Optional local sparse retrieval artefacts ─────────────────
        if RETRIEVAL_MODE not in {"hybrid", "dense"}:
            raise RuntimeError("RETRIEVAL_MODE must be 'hybrid' or 'dense'.")
        if RETRIEVAL_MODE == "hybrid":
            logger.info("Loading BM25 index from '%s'", bm25_index_path)
            self._bm25, self._bm25_chunk_ids, self._bm25_corpus = (
                self._load_bm25_artifacts(bm25_index_path, bm25_corpus_path)
            )
            logger.info("BM25 index ready — %d documents", len(self._bm25_chunk_ids))
            logger.info("Building chunk metadata map from '%s'", processed_data_dir)
            self._chunk_metadata = self._load_chunk_metadata(processed_data_dir)
            logger.info("Chunk metadata map ready — %d entries", len(self._chunk_metadata))
        else:
            self._bm25 = None
            self._bm25_chunk_ids = []
            self._bm25_corpus = {}
            self._chunk_metadata = {}
            logger.info("Dense-only retrieval mode — local BM25 loading disabled")

        # ── 3d: Dense query encoder ───────────────────────────────────────────
        if EMBEDDING_PROVIDER == "voyage":
            import voyageai

            if not VOYAGE_API_KEY:
                raise RuntimeError(
                    "EMBEDDING_PROVIDER=voyage requires VOYAGE_AI_KEY or "
                    "VOYAGE_API_KEY in environment/.env."
                )
            logger.info("Loading dense encoder 'Voyage AI %s'", VOYAGE_EMBED_MODEL)
            self._encoder = voyageai.Client(api_key=VOYAGE_API_KEY)
        elif EMBEDDING_PROVIDER == "azure":
            from langchain_openai import AzureOpenAIEmbeddings

            if not AZURE_OPENAI_API_KEY or not AZURE_OPENAI_ENDPOINT:
                raise RuntimeError(
                    "USE_OPENAI_EMBEDDINGS=true requires AZURE_OPENAI_API_KEY and "
                    "AZURE_OPENAI_ENDPOINT in environment/.env."
                )
            logger.info("Loading dense encoder 'Azure OpenAI %s'", AZURE_EMBED_DEPLOYMENT)
            self._encoder = AzureOpenAIEmbeddings(
                azure_deployment=AZURE_EMBED_DEPLOYMENT,
                azure_endpoint=AZURE_OPENAI_ENDPOINT,
                api_key=AZURE_OPENAI_API_KEY,
                api_version=AZURE_OPENAI_API_VERSION,
            )
        else:
            from sentence_transformers import SentenceTransformer

            logger.info("Loading dense encoder '%s'", embedding_model)
            self._encoder = SentenceTransformer(
                embedding_model,
                device="cpu",
            )
        logger.info("Dense encoder ready")

        # ── 3e: Reranker ──────────────────────────────────────────────────────
        if RERANKER_PROVIDER == "voyage":
            import voyageai

            if not VOYAGE_API_KEY:
                raise RuntimeError(
                    "RERANKER_PROVIDER=voyage requires VOYAGE_AI_KEY or "
                    "VOYAGE_API_KEY in environment/.env."
                )
            logger.info("Loading Voyage API reranker '%s'", VOYAGE_RERANK_MODEL)
            self._reranker = voyageai.Client(api_key=VOYAGE_API_KEY)
        else:
            from sentence_transformers import CrossEncoder

            logger.info("Loading cross-encoder reranker '%s'", reranker_model)
            self._reranker = CrossEncoder(
                reranker_model,
                device="cpu",
                max_length=512,
            )
        logger.info("Reranker ready")

    # ─────────────────────────────────────────────────────────────────────────
    # Private helpers — initialisation
    # ─────────────────────────────────────────────────────────────────────────

    @staticmethod
    def _load_bm25_artifacts(
        index_path: Path,
        corpus_path: Path,
    ) -> Tuple[BM25Okapi, List[str], Dict[str, str]]:
        """
        Deserialise BM25 artefacts produced by the Phase 1 ingestion pipeline.

        Args:
            index_path:   Path to the pickled dict with keys ``bm25``
                          (BM25Okapi instance) and ``chunk_ids`` (list of str).
            corpus_path:  Path to the JSON file mapping chunk_id → full text.

        Returns:
            Tuple of (BM25Okapi, chunk_ids, corpus_dict).

        Raises:
            FileNotFoundError: If either artefact file is missing.
        """
        for p in (index_path, corpus_path):
            if not p.exists():
                raise FileNotFoundError(
                    f"BM25 artefact not found: {p}. "
                    "Re-run the Phase 1 ingestion pipeline to regenerate it."
                )

        with index_path.open("rb") as fh:
            data: Dict[str, Any] = pickle.load(fh)

        with corpus_path.open("r", encoding="utf-8") as fh:
            corpus: Dict[str, str] = json.load(fh)

        if "bm25" not in data:
            raise KeyError(
                "BM25 index is missing required key 'bm25'. "
                f"Found keys: {sorted(data.keys())}"
            )

        if "chunk_ids" in data:
            return data["bm25"], data["chunk_ids"], corpus

        # Newer ingestion artifacts may store only `texts` without `chunk_ids`.
        # Reconstruct row ids by matching text values back to bm25_corpus.json.
        texts = data.get("texts")
        if isinstance(texts, list):
            text_to_ids: Dict[str, deque[str]] = defaultdict(deque)
            for cid, text in corpus.items():
                text_to_ids[text].append(str(cid))

            reconstructed_chunk_ids: List[str] = []
            unmatched = 0
            for idx, text in enumerate(texts):
                if text_to_ids.get(text):
                    reconstructed_chunk_ids.append(text_to_ids[text].popleft())
                else:
                    # Keep row alignment intact even when corpus mapping is incomplete.
                    reconstructed_chunk_ids.append(f"__bm25_row_{idx}")
                    unmatched += 1

            logger.warning(
                "BM25 index missing 'chunk_ids'; reconstructed %d ids from text mapping "
                "(%d unmatched rows).",
                len(reconstructed_chunk_ids),
                unmatched,
            )
            return data["bm25"], reconstructed_chunk_ids, corpus

        raise KeyError(
            "BM25 index missing both 'chunk_ids' and compatible 'texts' keys. "
            f"Found keys: {sorted(data.keys())}"
        )

    @staticmethod
    def _load_chunk_metadata(processed_data_dir: Path) -> Dict[str, Dict[str, Any]]:
        """
        Build a ``{chunk_id: metadata}`` lookup dict from the processed chunk
        JSON files written during ingestion.

        This map enables metadata filtering on BM25 results, which operate on
        the raw inverted index and do not have direct access to Qdrant payloads.

        Args:
            processed_data_dir: Directory containing ``*_chunks.json`` files.

        Returns:
            Dict mapping chunk_id (str UUID) to its metadata dict.
        """
        metadata_map: Dict[str, Dict[str, Any]] = {}
        chunk_files = sorted(processed_data_dir.glob("*_chunks.json"))

        if not chunk_files:
            logger.warning(
                "No '*_chunks.json' files found in '%s'. "
                "BM25 metadata filtering will be unavailable.",
                processed_data_dir,
            )
            return metadata_map

        for chunk_file in chunk_files:
            try:
                with chunk_file.open("r", encoding="utf-8") as fh:
                    chunks: List[Dict[str, Any]] = json.load(fh)
                for chunk in chunks:
                    cid = chunk.get("chunk_id", "")
                    if cid:
                        metadata_map[cid] = chunk.get("metadata", {})
                logger.debug(
                    "Loaded %d chunks from '%s'", len(chunks), chunk_file.name
                )
            except (json.JSONDecodeError, KeyError) as exc:
                logger.warning(
                    "Failed to parse chunk file '%s': %s", chunk_file.name, exc
                )

        return metadata_map

    # ─────────────────────────────────────────────────────────────────────────
    # Private helpers — query-time utilities
    # ─────────────────────────────────────────────────────────────────────────

    @staticmethod
    def _tokenize(text: str) -> List[str]:
        """
        Replicate the BM25 tokenisation applied at ingestion time so that
        query tokens are in the same vocabulary space as the index.

        Removes punctuation except hyphens (to preserve compound financial
        terms like "mark-to-market"), lowercases, and drops single-character
        tokens that carry no retrieval signal.
        """
        cleaned = re.sub(r"[^\w\s\-]", " ", text.lower())
        return [tok for tok in cleaned.split() if len(tok) > 1]

    def _build_query_vector(self, query: str) -> List[float]:
        """
        Encode a natural-language query into a dense vector using the BGE
        query instruction prefix.

        BAAI/bge-large-en-v1.5 was trained with asymmetric encoding:
          • Documents are encoded bare (no prefix) at ingestion time.
          • Queries are prefixed with a task instruction at retrieval time.
        Applying the prefix at query time while omitting it for documents is
        critical for achieving the model's stated MTEB retrieval performance.

        Args:
            query: Raw user query string.

        Returns:
            L2-normalised float vector of length EMBEDDING_DIM (1024).
        """
        if EMBEDDING_PROVIDER == "voyage":
            result = self._encoder.embed(
                [query],
                model=VOYAGE_EMBED_MODEL,
                input_type="query",
            )
            return [float(v) for v in result.embeddings[0]]

        if EMBEDDING_PROVIDER == "azure":
            vector = self._encoder.embed_query(query)
            return [float(v) for v in vector]

        instructed_query = _BGE_QUERY_INSTRUCTION + query
        vector: np.ndarray = self._encoder.encode(
            instructed_query,
            normalize_embeddings=True,
            show_progress_bar=False,
        )
        return vector.tolist()

    def _build_qdrant_filter(
        self, filters: Optional[Dict[str, Any]]
    ) -> Optional[Filter]:
        """
        Convert a plain ``{field: value}`` dict into a Qdrant ``Filter``
        object with AND-semantics (all conditions must be satisfied).

        Supported filter keys mirror Qdrant payload fields set during ingestion:
          ``company_ticker``, ``fiscal_year``, ``document_type``,
          ``section_name``, ``chunk_index``.

        Args:
            filters: Optional dict of field → value pairs.  Passing ``None``
                     or an empty dict disables filtering (all documents match).

        Returns:
            A ``Filter`` object, or ``None`` if no filters were specified.
        """
        if not filters:
            return None

        conditions = [
            FieldCondition(key=str(k), match=MatchValue(value=v))
            for k, v in filters.items()
        ]
        return Filter(must=conditions)

    def _matches_filters(
        self,
        chunk_id: str,
        filters: Optional[Dict[str, Any]],
    ) -> bool:
        """
        Check whether a chunk's metadata satisfies all supplied filter
        conditions.  Used to apply metadata filtering in the BM25 retriever,
        which does not have native filter support.

        Args:
            chunk_id: UUID of the chunk to check.
            filters:  Dict of field → expected_value pairs.

        Returns:
            True if the chunk matches all filters (or if filters is empty).
        """
        if not filters:
            return True
        meta = self._chunk_metadata.get(chunk_id, {})
        return all(str(meta.get(k, "")) == str(v) for k, v in filters.items())

    # ─────────────────────────────────────────────────────────────────────────
    # Private synchronous retrieval — run inside executor threads
    # ─────────────────────────────────────────────────────────────────────────

    def _dense_search_sync(
        self,
        query: str,
        top_k: int,
        filters: Optional[Dict[str, Any]],
    ) -> List[RetrievedChunk]:
        """
        Synchronous dense retrieval via Qdrant HNSW approximate nearest
        neighbours.  Intended to run inside a ThreadPoolExecutor thread.

        Uses ``query_points`` (the current Qdrant SDK API) with graceful
        fallback to the legacy ``search`` method for backward compatibility.

        Args:
            query:   Natural-language query string.
            top_k:   Maximum number of results to return.
            filters: Optional metadata filter dict.

        Returns:
            List of ``RetrievedChunk`` objects ordered by descending cosine
            similarity score, length ≤ top_k.
        """
        logger.debug("Dense search | top_k=%d | filters=%s", top_k, filters)
        query_vector = self._build_query_vector(query)
        qdrant_filter = self._build_qdrant_filter(filters)

        try:
            # Prefer the current query_points API (qdrant-client ≥ 1.7)
            response = self._qdrant.query_points(
                collection_name=self._collection_name,
                query=query_vector,
                query_filter=qdrant_filter,
                limit=top_k,
                with_payload=True,
            )
            hits = response.points
        except AttributeError:
            # Fallback for older qdrant-client versions that only expose search()
            hits = self._qdrant.search(
                collection_name=self._collection_name,
                query_vector=query_vector,
                query_filter=qdrant_filter,
                limit=top_k,
                with_payload=True,
            )

        results: List[RetrievedChunk] = []
        for hit in hits:
            payload = hit.payload or {}
            text = str(payload.pop("text", ""))
            results.append(
                RetrievedChunk(
                    chunk_id=str(hit.id),
                    text=text,
                    metadata=payload,
                    dense_score=float(hit.score),
                )
            )

        logger.debug("Dense search returned %d results", len(results))
        return results

    def _sparse_search_sync(
        self,
        query: str,
        top_k: int,
        filters: Optional[Dict[str, Any]],
    ) -> List[RetrievedChunk]:
        """
        Synchronous BM25 retrieval with optional metadata filtering.
        Intended to run inside a ThreadPoolExecutor thread.

        BM25 does not natively support structured filters.  We emulate them
        by zeroing out the scores of chunks whose metadata does not match the
        requested filter, then sorting the remaining documents.  This is
        O(N) in the corpus size but runs in native NumPy and is fast enough
        for corpora of ≤ 100k chunks.

        Args:
            query:   Natural-language query string.
            top_k:   Maximum number of results to return.
            filters: Optional metadata filter dict.

        Returns:
            List of ``RetrievedChunk`` objects ordered by descending BM25 score,
            length ≤ top_k.
        """
        logger.debug("Sparse search | top_k=%d | filters=%s", top_k, filters)
        tokens = self._tokenize(query)
        scores: np.ndarray = self._bm25.get_scores(tokens)

        # Apply metadata filtering by masking non-matching chunk scores to 0.
        if filters:
            for i, chunk_id in enumerate(self._bm25_chunk_ids):
                if not self._matches_filters(chunk_id, filters):
                    scores[i] = 0.0

        # Retrieve indices of the top_k highest-scoring documents.
        top_indices: np.ndarray = np.argsort(scores)[::-1][:top_k]

        results: List[RetrievedChunk] = []
        for idx in top_indices:
            score = float(scores[idx])
            if score <= 0.0:
                # All remaining candidates scored zero — stop early.
                break
            chunk_id = str(self._bm25_chunk_ids[int(idx)])
            text = self._bm25_corpus.get(chunk_id, "")
            metadata = self._chunk_metadata.get(chunk_id, {})
            results.append(
                RetrievedChunk(
                    chunk_id=chunk_id,
                    text=text,
                    metadata=dict(metadata),
                    sparse_score=score,
                )
            )

        logger.debug("Sparse search returned %d results", len(results))
        return results

    # ─────────────────────────────────────────────────────────────────────────
    # Async retrieval methods
    # ─────────────────────────────────────────────────────────────────────────

    async def _get_dense_results(
        self,
        query: str,
        top_k: int,
        filters: Optional[Dict[str, Any]] = None,
    ) -> List[RetrievedChunk]:
        """
        Async wrapper around dense Qdrant retrieval.

        Offloads the synchronous Qdrant call to the executor thread pool so
        the event loop remains free to drive the concurrent BM25 retrieval
        and any other coroutines.

        Args:
            query:   Natural-language query string.
            top_k:   Number of dense candidates to retrieve.
            filters: Optional metadata filter dict passed to Qdrant.

        Returns:
            List of ``RetrievedChunk`` with ``dense_score`` populated.
        """
        loop = asyncio.get_running_loop()
        fn = functools.partial(self._dense_search_sync, query, top_k, filters)
        return await loop.run_in_executor(self._executor, fn)

    async def _get_sparse_results(
        self,
        query: str,
        top_k: int,
        filters: Optional[Dict[str, Any]] = None,
    ) -> List[RetrievedChunk]:
        """
        Async wrapper around BM25 sparse retrieval.

        Offloads the synchronous BM25 scoring to the executor thread pool.
        Despite BM25 being in-memory, it can dominate wall time for large
        corpora due to numpy argsort, so keeping it off the event loop is
        correct practice.

        Args:
            query:   Natural-language query string.
            top_k:   Number of sparse candidates to retrieve.
            filters: Optional metadata filter dict applied via metadata map.

        Returns:
            List of ``RetrievedChunk`` with ``sparse_score`` populated.
        """
        loop = asyncio.get_running_loop()
        fn = functools.partial(self._sparse_search_sync, query, top_k, filters)
        return await loop.run_in_executor(self._executor, fn)

    # ─────────────────────────────────────────────────────────────────────────
    # RRF + Reranking
    # ─────────────────────────────────────────────────────────────────────────

    def _reciprocal_rank_fusion(
        self,
        dense_results: List[RetrievedChunk],
        sparse_results: List[RetrievedChunk],
        k: Optional[int] = None,
    ) -> List[RetrievedChunk]:
        """
        Merge two ranked lists using Reciprocal Rank Fusion.

        Algorithm:
          1. For each unique chunk_id across both lists, compute:
               RRF_score(d) = Σ_{r} 1 / (k + rank_r(d))
             where rank_r(d) is 1-indexed position in retriever r's list.
             Documents absent from a list contribute 0 for that retriever.
          2. Sort all documents by descending RRF score.
          3. Merge per-document metadata (dense_score, sparse_score) into
             a single RetrievedChunk object for downstream access.

        Args:
            dense_results:   Ordered list from dense retrieval (best first).
            sparse_results:  Ordered list from BM25 retrieval (best first).
            k:               RRF dampening constant.  Defaults to self._rrf_k.

        Returns:
            List of ``RetrievedChunk`` with ``rrf_score`` populated, sorted
            descending by RRF score.  Length = |union(dense, sparse)|.
        """
        k = k if k is not None else self._rrf_k

        # Build O(1) lookup maps: chunk_id → (rank, RetrievedChunk)
        dense_map: Dict[str, Tuple[int, RetrievedChunk]] = {
            chunk.chunk_id: (rank, chunk)
            for rank, chunk in enumerate(dense_results, start=1)
        }
        sparse_map: Dict[str, Tuple[int, RetrievedChunk]] = {
            chunk.chunk_id: (rank, chunk)
            for rank, chunk in enumerate(sparse_results, start=1)
        }

        all_chunk_ids = set(dense_map.keys()) | set(sparse_map.keys())
        fused: List[RetrievedChunk] = []

        for chunk_id in all_chunk_ids:
            rrf_score = 0.0

            # Retrieve the canonical RetrievedChunk object (prefer dense copy,
            # which carries the full Qdrant payload).
            if chunk_id in dense_map:
                d_rank, d_chunk = dense_map[chunk_id]
                rrf_score += 1.0 / (k + d_rank)
                merged = RetrievedChunk(
                    chunk_id=chunk_id,
                    text=d_chunk.text,
                    metadata=d_chunk.metadata,
                    dense_score=d_chunk.dense_score,
                )
            else:
                _, s_chunk = sparse_map[chunk_id]
                merged = RetrievedChunk(
                    chunk_id=chunk_id,
                    text=s_chunk.text,
                    metadata=s_chunk.metadata,
                )

            if chunk_id in sparse_map:
                s_rank, s_chunk = sparse_map[chunk_id]
                rrf_score += 1.0 / (k + s_rank)
                merged.sparse_score = s_chunk.sparse_score

            merged.rrf_score = rrf_score
            fused.append(merged)

        fused.sort(key=lambda c: c.rrf_score or 0.0, reverse=True)
        logger.debug(
            "RRF merged %d dense + %d sparse → %d unique candidates",
            len(dense_results),
            len(sparse_results),
            len(fused),
        )
        return fused

    def _rerank_with_cross_encoder(
        self,
        query: str,
        candidates: List[RetrievedChunk],
    ) -> List[RetrievedChunk]:
        """
        Score candidates with a cross-encoder and return them sorted by
        descending relevance score.

        The cross-encoder (BAAI/bge-reranker-base) is a BERT-style model
        fine-tuned on MS-MARCO and other retrieval benchmarks.  It takes
        a list of (query, passage) string pairs and returns a logit score
        per pair.  No sigmoid is applied — raw logits are sufficient for
        ranking purposes.

        Batching strategy:
          All (query, passage) pairs are scored in a single forward pass
          (or batched transparently by sentence-transformers).  For ≤ 20
          candidates on CPU this typically completes in under 2 seconds.

        Args:
            query:       The original user query.
            candidates:  Shortlisted chunks from RRF.  The ``text`` field
                         must be populated (not empty).

        Returns:
            The same ``RetrievedChunk`` objects with ``rerank_score``
            populated, sorted by descending rerank score.
        """
        if not candidates:
            return []

        if RERANKER_PROVIDER == "voyage":
            response = self._reranker.rerank(
                query=query,
                documents=[candidate.text for candidate in candidates],
                model=VOYAGE_RERANK_MODEL,
                top_k=len(candidates),
            )
            for result in response.results:
                candidates[result.index].rerank_score = float(result.relevance_score)
            return sorted(
                candidates,
                key=lambda candidate: candidate.rerank_score or 0.0,
                reverse=True,
            )

        pairs: List[Tuple[str, str]] = [(query, c.text) for c in candidates]
        scores: np.ndarray = self._reranker.predict(
            pairs,
            show_progress_bar=False,
        )

        for chunk, score in zip(candidates, scores):
            chunk.rerank_score = float(score)

        reranked = sorted(candidates, key=lambda c: c.rerank_score or 0.0, reverse=True)
        logger.debug(
            "Cross-encoder reranked %d candidates; top score=%.4f",
            len(reranked),
            reranked[0].rerank_score if reranked else float("nan"),
        )
        return reranked

    # ─────────────────────────────────────────────────────────────────────────
    # Public API
    # ─────────────────────────────────────────────────────────────────────────

    async def retrieve(
        self,
        query: str,
        top_k: int = 20,
        rerank_top_n: int = 10,
        filters: Optional[Dict[str, Any]] = None,
    ) -> List[RetrievedChunk]:
        """
        End-to-end hybrid retrieval: Dense ∥ Sparse → RRF → Cross-Encoder.

        Pipeline steps:
          1. Concurrently retrieve ``top_k`` candidates from Qdrant (dense)
             and BM25 (sparse) using ``asyncio.gather``.
          2. Merge ranked lists with RRF (k=60).
          3. Rerank the top ``rerank_top_n`` RRF candidates with the
             cross-encoder and return the final sorted list.

        The returned list has at most ``rerank_top_n`` elements.  Every
        element has ``dense_score``, ``sparse_score``, ``rrf_score``, and
        ``rerank_score`` populated where applicable (None if the chunk was
        absent from one of the retrievers).

        Args:
            query:        Natural-language query string.
            top_k:        Number of candidates per retriever (dense and sparse
                          each retrieve this many before fusion).  A larger
                          value increases recall at the cost of more RRF
                          candidates reaching the cross-encoder.
            rerank_top_n: Number of RRF-fused candidates to send to the
                          cross-encoder.  Determines the size of the final
                          result list.  Typical values: 5–20.
            filters:      Optional dict of metadata field → value pairs for
                          structured filtering.  Example::

                            {"company_ticker": "NVDA", "fiscal_year": "2024"}

                          Filters are applied natively in Qdrant and via a
                          metadata mask in BM25 (using the preloaded chunk
                          metadata map built at initialisation).

        Returns:
            List of up to ``rerank_top_n`` ``RetrievedChunk`` objects sorted
            by descending ``rerank_score`` (cross-encoder relevance).

        Raises:
            RuntimeError: If both dense and sparse retrieval return zero
                          results (empty corpus or over-restrictive filters).

        Example:
            >>> import asyncio
            >>> retriever = HybridRetriever()
            >>> results = asyncio.run(retriever.retrieve(
            ...     query="inventory provisions fiscal 2024",
            ...     filters={"company_ticker": "NVDA", "fiscal_year": "2024"},
            ...     top_k=20,
            ...     rerank_top_n=10,
            ... ))
            >>> for r in results:
            ...     print(r.rerank_score, r.chunk_id)
        """
        logger.info(
            "retrieve | query=%r | top_k=%d | rerank_top_n=%d | filters=%s",
            query[:80],
            top_k,
            rerank_top_n,
            filters,
        )

        # ── Step 1: Retrieve candidates ────────────────────────────────────
        if RETRIEVAL_MODE == "dense":
            dense_results = await self._get_dense_results(query, top_k, filters)
            sparse_results = []
        else:
            dense_results, sparse_results = await asyncio.gather(
                self._get_dense_results(query, top_k, filters),
                self._get_sparse_results(query, top_k, filters),
            )

        if not dense_results and not sparse_results:
            raise RuntimeError(
                f"Both dense and sparse retrieval returned zero results for "
                f"query={query!r} with filters={filters}. "
                "Check that the collection is populated and filters are valid."
            )

        # ── Step 2: RRF fusion (hybrid) or preserve cloud dense rank ────────
        if RETRIEVAL_MODE == "dense":
            fused = dense_results
            for rank, chunk in enumerate(fused, start=1):
                chunk.rrf_score = 1.0 / (self._rrf_k + rank)
        else:
            fused = self._reciprocal_rank_fusion(dense_results, sparse_results)

        # ── Step 3: Shortlist for cross-encoder ────────────────────────────
        shortlist = fused[:rerank_top_n]

        # ── Step 4: Cross-encoder reranking ────────────────────────────────
        reranked = self._rerank_with_cross_encoder(query, shortlist)

        logger.info(
            "retrieve complete | fused_pool=%d | reranked=%d | "
            "top_chunk=%s | top_rerank_score=%.4f",
            len(fused),
            len(reranked),
            reranked[0].chunk_id if reranked else "N/A",
            reranked[0].rerank_score if reranked else float("nan"),
        )
        return reranked

    def close(self) -> None:
        """Release external resources. Call at application shutdown."""
        try:
            self._qdrant.close()
        except Exception as exc:  # best-effort shutdown
            logger.debug("Qdrant close skipped: %s", exc)
        try:
            self._executor.shutdown(wait=False)
        except Exception as exc:  # best-effort shutdown
            logger.debug("Executor shutdown skipped: %s", exc)

    def __enter__(self) -> "HybridRetriever":
        return self

    def __exit__(self, *_: Any) -> None:
        self.close()
