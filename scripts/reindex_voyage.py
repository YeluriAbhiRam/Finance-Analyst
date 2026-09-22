"""Build an isolated Qdrant Cloud collection using Voyage embeddings.

This reuses the persisted chunks in data/processed; it does not reparse filings,
rechunk documents, or modify the existing Azure/BGE collection or BM25 index.
QDRANT_URL and QDRANT_API_KEY are mandatory; local fallback is intentionally
disabled so this command cannot silently build another local vector index.

Usage:
    PYTHONPATH=. .venv/bin/python scripts/reindex_voyage.py

Optional environment variables:
    VOYAGE_COLLECTION_NAME=sec_10k_filings_voyage_finance_2
    VOYAGE_EMBED_MODEL=voyage-finance-2
    VOYAGE_EMBED_DIM=1024
    VOYAGE_EMBED_BATCH_SIZE=32
    VOYAGE_REINDEX_RECREATE=true

The resumable checkpoint is explicitly named for Qdrant Cloud indexing and
Voyage AI embedding so it cannot be confused with evaluation output.
"""

from __future__ import annotations

import json
import logging
import os
from pathlib import Path
from typing import Any

import voyageai
from dotenv import load_dotenv
from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance,
    PayloadSchemaType,
    PointStruct,
    VectorParams,
)

load_dotenv()

from config.settings import (
    PROCESSED_DATA_DIR,
    PROJECT_ROOT,
    QDRANT_API_KEY,
    QDRANT_URL,
    VOYAGE_API_KEY,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
)
logger = logging.getLogger("reindex_voyage")

MODEL = os.getenv("VOYAGE_EMBED_MODEL", "voyage-finance-2")
COLLECTION = os.getenv(
    "VOYAGE_COLLECTION_NAME",
    f"sec_10k_filings_{MODEL.replace('-', '_')}",
)
DIMENSION = int(os.getenv("VOYAGE_EMBED_DIM", "1024"))
BATCH_SIZE = int(os.getenv("VOYAGE_EMBED_BATCH_SIZE", "32"))
RECREATE = os.getenv("VOYAGE_REINDEX_RECREATE", "false").lower() == "true"
MODEL_SLUG = MODEL.lower().replace("/", "-").replace("_", "-")
PROGRESS_PATH = (
    PROJECT_ROOT
    / "data"
    / "index"
    / f"qdrant-cloud-index_voyage-ai-cloud-embedding_{MODEL_SLUG}_progress.json"
)
LEGACY_PROGRESS_PATHS = (
    PROJECT_ROOT / "data" / "index" / f"{COLLECTION}_progress.json",
    PROJECT_ROOT
    / "data"
    / "index"
    / f"qdrant-cloud-index_voyage-ai-embedding_{MODEL_SLUG}_progress.json",
)
FILTERABLE_PAYLOAD_FIELDS = (
    "company_ticker",
    "fiscal_year",
    "document_type",
    "section_name",
)


def load_chunks() -> list[dict[str, Any]]:
    """Load chunks in a deterministic order so checkpoints remain valid."""
    chunks: list[dict[str, Any]] = []
    for path in sorted(Path(PROCESSED_DATA_DIR).glob("*_chunks.json")):
        rows = json.loads(path.read_text(encoding="utf-8"))
        for row in rows:
            if row.get("chunk_id") and row.get("text"):
                chunks.append(row)
    if not chunks:
        raise RuntimeError(f"No processed chunks found in {PROCESSED_DATA_DIR}")
    return chunks


def read_checkpoint(total: int) -> int:
    """Return the next chunk offset after validating checkpoint identity."""
    if not PROGRESS_PATH.exists():
        for legacy_path in LEGACY_PROGRESS_PATHS:
            if legacy_path.exists():
                legacy_path.replace(PROGRESS_PATH)
                logger.info("Renamed legacy checkpoint to '%s'", PROGRESS_PATH.name)
                break
    if not PROGRESS_PATH.exists():
        return 0
    saved = json.loads(PROGRESS_PATH.read_text(encoding="utf-8"))
    expected = {
        "model": MODEL,
        "collection": COLLECTION,
        "dimension": DIMENSION,
        "total": total,
    }
    if any(saved.get(key) != value for key, value in expected.items()):
        raise RuntimeError(
            f"Checkpoint {PROGRESS_PATH} does not match this run. "
            "Set VOYAGE_REINDEX_RECREATE=true to start cleanly."
        )
    return int(saved.get("completed", 0))


def write_checkpoint(completed: int, total: int) -> None:
    """Atomically persist progress after each durable Qdrant upsert."""
    payload = {
        "model": MODEL,
        "collection": COLLECTION,
        "dimension": DIMENSION,
        "completed": completed,
        "total": total,
    }
    temporary = PROGRESS_PATH.with_suffix(".tmp")
    temporary.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    temporary.replace(PROGRESS_PATH)


def embed_batch(
    client: voyageai.Client,
    rows: list[dict[str, Any]],
) -> list[list[float]]:
    """Embed a batch, splitting it when its aggregate token count is too high."""
    try:
        response = client.embed(
            [row["text"] for row in rows],
            model=MODEL,
            input_type="document",
            truncation=True,
        )
        return response.embeddings
    except voyageai.error.InvalidRequestError as exc:
        if len(rows) == 1 or "max allowed tokens per submitted batch" not in str(exc):
            raise
        midpoint = len(rows) // 2
        logger.warning(
            "Voyage batch of %d chunks exceeded token ceiling; splitting into %d + %d",
            len(rows),
            midpoint,
            len(rows) - midpoint,
        )
        return embed_batch(client, rows[:midpoint]) + embed_batch(client, rows[midpoint:])


def ensure_payload_indexes(qdrant: QdrantClient) -> None:
    """Create keyword indexes required by Qdrant Cloud metadata filters."""
    for field_name in FILTERABLE_PAYLOAD_FIELDS:
        qdrant.create_payload_index(
            collection_name=COLLECTION,
            field_name=field_name,
            field_schema=PayloadSchemaType.KEYWORD,
            wait=True,
        )
        logger.info("Payload index ready: %s", field_name)


def prepare_collection(qdrant: QdrantClient) -> None:
    """Create or reset the target collection and its filter indexes."""
    existing = {item.name for item in qdrant.get_collections().collections}
    if RECREATE and COLLECTION in existing:
        logger.warning("Deleting existing collection '%s'", COLLECTION)
        qdrant.delete_collection(COLLECTION)
        PROGRESS_PATH.unlink(missing_ok=True)
        for legacy_path in LEGACY_PROGRESS_PATHS:
            legacy_path.unlink(missing_ok=True)
        existing.remove(COLLECTION)

    if COLLECTION not in existing:
        qdrant.create_collection(
            collection_name=COLLECTION,
            vectors_config=VectorParams(size=DIMENSION, distance=Distance.COSINE),
        )
        logger.info("Created collection '%s' (dimension=%d)", COLLECTION, DIMENSION)

    ensure_payload_indexes(qdrant)


def build_points(
    batch: list[dict[str, Any]],
    embeddings: list[list[float]],
) -> list[PointStruct]:
    """Validate vectors and combine them with chunk payloads."""
    points: list[PointStruct] = []
    for row, vector in zip(batch, embeddings):
        if len(vector) != DIMENSION:
            raise RuntimeError(
                f"Model {MODEL} returned dimension {len(vector)}; expected {DIMENSION}"
            )
        points.append(
            PointStruct(
                id=row["chunk_id"],
                vector=vector,
                payload={"text": row["text"], **(row.get("metadata") or {})},
            )
        )
    return points


def main() -> None:
    if not VOYAGE_API_KEY:
        raise RuntimeError("Set VOYAGE_AI_KEY or VOYAGE_API_KEY in .env")
    if not QDRANT_URL or not QDRANT_API_KEY:
        raise RuntimeError(
            "Voyage embeddings need a vector database. Set QDRANT_URL and "
            "QDRANT_API_KEY for Qdrant Cloud in .env; this script intentionally "
            "refuses to write the Voyage index to local Qdrant."
        )

    chunks = load_chunks()
    qdrant = QdrantClient(url=QDRANT_URL, api_key=QDRANT_API_KEY)
    prepare_collection(qdrant)

    offset = read_checkpoint(len(chunks))
    client = voyageai.Client(api_key=VOYAGE_API_KEY)
    logger.info(
        "Indexing %d chunks with %s into %s (resuming at %d)",
        len(chunks),
        MODEL,
        COLLECTION,
        offset,
    )

    for start in range(offset, len(chunks), BATCH_SIZE):
        batch = chunks[start : start + BATCH_SIZE]
        embeddings = embed_batch(client, batch)
        points = build_points(batch, embeddings)
        qdrant.upsert(collection_name=COLLECTION, points=points, wait=True)
        completed = start + len(batch)
        write_checkpoint(completed, len(chunks))
        logger.info("Indexed %d/%d chunks", completed, len(chunks))

    count = qdrant.count(collection_name=COLLECTION, exact=True).count
    if count != len(chunks):
        raise RuntimeError(
            f"Collection contains {count} points but {len(chunks)} chunks were expected"
        )
    logger.info("Voyage index complete: collection=%s points=%d", COLLECTION, count)


if __name__ == "__main__":
    main()
