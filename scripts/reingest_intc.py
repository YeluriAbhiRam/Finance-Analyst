"""
scripts/reingest_intc.py
========================
Targeted re-ingestion for Intel (INTC) 10-K filings.

Uses a single QdrantClient throughout to avoid the file-lock conflict.
Steps:
  1. Parse & chunk Intel HTM files → save JSONs
  2. Embed the chunks
  3. Delete old INTC points + upsert new ones (single client)
  4. Rebuild BM25 from ALL processed JSONs
"""

import json, logging, os, pickle, sys, uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from dotenv import load_dotenv
load_dotenv()

logging.basicConfig(level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    datefmt="%Y-%m-%dT%H:%M:%S")
logger = logging.getLogger("reingest_intc")

from src.ingestion import (
    PROCESSED_DATA_DIR, INDEX_DIR, QDRANT_PATH, QDRANT_COLLECTION_NAME,
    HTMLParser, HierarchicalSemanticChunker, MetadataExtractor, DocumentChunk,
    build_embedding_model,
)
from qdrant_client import QdrantClient
from qdrant_client.models import Filter, FieldCondition, MatchValue
from rank_bm25 import BM25Okapi

HTML_DIR = Path(os.environ.get("HTML_DATA_DIR",
    "/Users/abhiram/Desktop/Data Storage Folders/Annual Reports HTML"))
INTC_FILES = ["intc-2023.htm", "intc-2024.htm", "intc-2025.htm"]
BATCH_SIZE = 64


def parse_and_chunk(emb_model):
    html_parser = HTMLParser()
    meta_extractor = MetadataExtractor()
    chunker = HierarchicalSemanticChunker(emb_model)
    all_chunks = []
    for fname in INTC_FILES:
        fpath = HTML_DIR / fname
        if not fpath.exists():
            logger.error(f"File not found: {fpath}"); sys.exit(1)
        full_text, _ = html_parser.parse(fpath)
        base_meta = meta_extractor.extract(fpath, doc_text=full_text[:5_000])
        logger.info(f"[{fname}] ticker={base_meta['company_ticker']}, year={base_meta['fiscal_year']}")
        chunk_tuples = chunker.chunk(full_text)
        file_chunks = []
        for idx, (section_name, chunk_text) in enumerate(chunk_tuples):
            if len(chunk_text.strip()) < 50: continue
            file_chunks.append(DocumentChunk(
                chunk_id=str(uuid.uuid5(uuid.NAMESPACE_URL, f"{fpath.stem}::{idx}::{chunk_text[:120]}")),
                text=chunk_text,
                metadata={**base_meta, "section_name": section_name, "chunk_index": idx, "char_count": len(chunk_text)},
            ))
        out_path = PROCESSED_DATA_DIR / f"{fpath.stem}_chunks.json"
        with open(out_path, "w", encoding="utf-8") as fh:
            json.dump([{"chunk_id": c.chunk_id, "metadata": c.metadata, "text": c.text} for c in file_chunks], fh, indent=2, ensure_ascii=False)
        logger.info(f"[{fname}] Persisted {len(file_chunks)} chunks -> {out_path}")
        all_chunks.extend(file_chunks)
    logger.info(f"Total new INTC chunks: {len(all_chunks)}")
    return all_chunks


def embed_chunks(chunks, emb_model):
    logger.info(f"Embedding {len(chunks)} chunks ...")
    embeddings = emb_model.embed_documents([c.text for c in chunks])
    for chunk, emb in zip(chunks, embeddings):
        chunk.embedding = emb
    logger.info("Embedding complete.")


def upsert_to_qdrant(client, chunks):
    client.delete(collection_name=QDRANT_COLLECTION_NAME,
        points_selector=Filter(must=[FieldCondition(key="company_ticker", match=MatchValue(value="INTC"))]))
    after = client.get_collection(QDRANT_COLLECTION_NAME).points_count
    logger.info(f"Deleted old INTC points. Qdrant: {after} points remaining.")
    points = [c.to_qdrant_point() for c in chunks]
    for i in range(0, len(points), BATCH_SIZE):
        batch = points[i:i+BATCH_SIZE]
        client.upsert(collection_name=QDRANT_COLLECTION_NAME, points=batch)
        logger.info(f"Upserted batch {i//BATCH_SIZE+1} ({len(batch)} pts)")
    info = client.get_collection(QDRANT_COLLECTION_NAME)
    logger.info(f"Qdrant final: points={info.points_count}, status={info.status}")


def rebuild_bm25():
    json_files = sorted(PROCESSED_DATA_DIR.glob("*_chunks.json"))
    all_texts = []
    for jf in json_files:
        data = json.load(open(jf, encoding="utf-8"))
        all_texts.extend(c["text"] for c in data)
        logger.info(f"  BM25: {len(data)} chunks from {jf.name}")
    logger.info(f"Building BM25 over {len(all_texts):,} chunks ...")
    bm25 = BM25Okapi([t.lower().split() for t in all_texts])
    bm25_path = INDEX_DIR / "bm25_index.pkl"
    INDEX_DIR.mkdir(parents=True, exist_ok=True)
    with open(bm25_path, "wb") as fh:
        pickle.dump({"bm25": bm25, "texts": all_texts}, fh)
    logger.info(f"BM25 saved -> {bm25_path} ({len(all_texts):,} docs)")


def main():
    logger.info("=" * 60)
    logger.info("  INTC RE-INGESTION")
    logger.info("=" * 60)
    emb_model = build_embedding_model()

    logger.info("[1/4] Parsing & chunking Intel HTM files ...")
    chunks = parse_and_chunk(emb_model)

    logger.info("[2/4] Embedding chunks ...")
    embed_chunks(chunks, emb_model)

    logger.info("[3/4] Qdrant: delete old INTC + upsert new ...")
    client = QdrantClient(path=QDRANT_PATH)
    upsert_to_qdrant(client, chunks)

    logger.info("[4/4] Rebuilding BM25 ...")
    rebuild_bm25()

    logger.info("=" * 60)
    logger.info(f"  DONE — {len(chunks)} INTC chunks indexed")
    logger.info("=" * 60)


if __name__ == "__main__":
    main()
