"""
config/settings.py
==================
Central configuration for the Multi-Agent Corrective RAG Platform.

All paths and model hyperparameters are defined here.
Override any setting at runtime by setting the corresponding environment
variable (e.g. export EMBEDDING_MODEL=text-embedding-3-small) or via .env.
"""

import os
from pathlib import Path

# ─── Project Root ─────────────────────────────────────────────────────────────

# config/ → project root  (2 levels: config/settings.py → config/ → root)
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# ─── Directory Paths ──────────────────────────────────────────────────────────

# Raw 10-K PDF files — points to the actual Annual Reports folder.
# Override with RAW_DATA_DIR env var if needed.
RAW_DATA_DIR = Path(
    os.getenv(
        "RAW_DATA_DIR",
        "/Users/abhiram/Desktop/Data Storage Folders/Annual Reports",
    )
)

# Processed chunk JSON files saved here (for inspection / pipeline replay)
PROCESSED_DATA_DIR = PROJECT_ROOT / "data" / "processed"

# BM25 serialised index lives here
INDEX_DIR = PROJECT_ROOT / "data" / "index"

# ─── Vector Database (Qdrant — local, no Docker required) ─────────────────────

# On-disk path for Qdrant's SQLite-backed persistence
QDRANT_PATH = str(PROJECT_ROOT / "data" / "qdrant_local")

# Set both values to use Qdrant Cloud instead of the local on-disk database.
# The URL has the form https://<cluster-id>.<region>.aws.cloud.qdrant.io:6333.
QDRANT_URL: str = os.getenv("QDRANT_URL", "")
QDRANT_API_KEY: str = os.getenv("QDRANT_API_KEY", "")

# Name of the Qdrant collection that holds 10-K chunk vectors. Override this
# when evaluating another embedding model so vector spaces never get mixed.
QDRANT_COLLECTION_NAME = os.getenv("QDRANT_COLLECTION_NAME", "sec_10k_filings")

# ─── Embedding Model ──────────────────────────────────────────────────────────

# Set USE_OPENAI_EMBEDDINGS=true in .env to switch from BGE → OpenAI
USE_OPENAI_EMBEDDINGS: bool = (
    os.getenv("USE_OPENAI_EMBEDDINGS", "false").lower() == "true"
)

# Provider selection supersedes USE_OPENAI_EMBEDDINGS when explicitly set.
# Keeping the legacy flag as the fallback avoids changing existing deployments.
EMBEDDING_PROVIDER: str = os.getenv(
    "EMBEDDING_PROVIDER",
    "azure" if USE_OPENAI_EMBEDDINGS else "huggingface",
).lower()

# HuggingFace model identifier (used when USE_OPENAI_EMBEDDINGS=false)
# BAAI/bge-large-en-v1.5 consistently ranks in the MTEB top-5 for retrieval
# and produces 1024-dim vectors — excellent for financial domain text.
EMBEDDING_MODEL: str = os.getenv("EMBEDDING_MODEL", "BAAI/bge-large-en-v1.5")

# Vector dimension — must match the chosen model exactly:
#   BAAI/bge-large-en-v1.5      → 1024
#   BAAI/bge-base-en-v1.5       → 768
#   text-embedding-3-small       → 1536
_default_dim = "1536" if EMBEDDING_PROVIDER == "azure" else "1024"
EMBEDDING_DIM: int = int(os.getenv("EMBEDDING_DIM", _default_dim))

# ─── Voyage AI (embedding + reranking APIs; vectors remain in Qdrant) ─────────

# Accept the user's existing variable name while also supporting Voyage's
# conventional VOYAGE_API_KEY spelling.
VOYAGE_API_KEY: str = os.getenv("VOYAGE_AI_KEY") or os.getenv("VOYAGE_API_KEY", "")
VOYAGE_EMBED_MODEL: str = os.getenv("VOYAGE_EMBED_MODEL", "voyage-finance-2")
RERANKER_PROVIDER: str = os.getenv("RERANKER_PROVIDER", "local").lower()
VOYAGE_RERANK_MODEL: str = os.getenv("VOYAGE_RERANK_MODEL", "rerank-2.5")

# "hybrid" preserves local BM25 + dense RRF. "dense" avoids loading local
# BM25, allowing Voyage + Qdrant Cloud retrieval to run entirely remotely.
RETRIEVAL_MODE: str = os.getenv("RETRIEVAL_MODE", "hybrid").lower()

# ─── Azure OpenAI (used when USE_OPENAI_EMBEDDINGS=true) ──────────────────────

AZURE_OPENAI_API_KEY: str = os.getenv("AZURE_OPENAI_API_KEY", "")
AZURE_OPENAI_ENDPOINT: str = os.getenv("AZURE_OPENAI_ENDPOINT", "")
AZURE_OPENAI_API_VERSION: str = os.getenv("AZURE_OPENAI_API_VERSION", "2024-12-01-preview")

# Deployment name for the embedding model on Azure OpenAI
AZURE_EMBED_DEPLOYMENT: str = os.getenv("AZURE_EMBED_MODEL_ID", "vg-text-embedding-3-small")

# ─── Semantic Chunking Hyperparameters ────────────────────────────────────────

# breakpoint_threshold_type controls how SemanticChunker detects topic shifts.
# Options: "percentile" | "standard_deviation" | "interquartile"
# "percentile" with a high value (90-95) gives large, coherent chunks —
# ideal for 10-K narrative sections like MD&A.
SEMANTIC_BREAKPOINT_THRESHOLD_TYPE: str = os.getenv(
    "SEMANTIC_BREAKPOINT_THRESHOLD_TYPE", "percentile"
)

# Higher value → fewer / larger chunks.  Lower → more granular chunks.
# 95th percentile is a good default for dense financial filings.
SEMANTIC_BREAKPOINT_THRESHOLD_AMOUNT: float = float(
    os.getenv("SEMANTIC_BREAKPOINT_THRESHOLD_AMOUNT", "95")
)

# ─── Pipeline Concurrency ─────────────────────────────────────────────────────

# Max PDFs processed in parallel.  Each PDF can require ~2-4 GB RAM during
# embedding inference — tune this based on available machine memory.
MAX_CONCURRENT_PDFS: int = int(os.getenv("MAX_CONCURRENT_PDFS", "4"))

# ─── Answer Generation ────────────────────────────────────────────────────────

# Sampling temperature for grounded answer synthesis (0.0 = deterministic).
GENERATION_TEMPERATURE: float = float(os.getenv("GENERATION_TEMPERATURE", "0.0"))

# Truncate each evidence passage to this many characters before prompting.
GENERATION_MAX_EVIDENCE_CHARS: int = int(
    os.getenv("GENERATION_MAX_EVIDENCE_CHARS", "4000")
)
