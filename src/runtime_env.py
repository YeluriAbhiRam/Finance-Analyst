"""
src/runtime_env.py
==================
Runtime environment checks for the cloud demo (local or Hugging Face Spaces).

Validates that required API credentials are present and that the cloud stack
settings are coherent. Does not invent a second configuration system — it
reads the same environment variables already used by ``config.settings`` and
``src.llm``.
"""

from __future__ import annotations

import os
from typing import List, Tuple


def _present(*names: str) -> bool:
    return any(bool(os.getenv(name, "").strip()) for name in names)


def mistral_api_key() -> str:
    """
    Resolve the Mistral API key using the project's established name, with a
    documented Hugging Face alias for convenience.
    """
    return (
        os.getenv("MISTRAL_AI_STUDIO_KEY", "").strip()
        or os.getenv("MISTRAL_API_KEY", "").strip()
    )


def voyage_api_key() -> str:
    """Resolve Voyage key (``VOYAGE_API_KEY`` or legacy ``VOYAGE_AI_KEY``)."""
    return (
        os.getenv("VOYAGE_API_KEY", "").strip()
        or os.getenv("VOYAGE_AI_KEY", "").strip()
    )


def required_secret_status() -> List[Tuple[str, bool]]:
    """
    Return ``(display_name, is_set)`` for each required cloud secret.

    Display names match the primary project env vars documented for Spaces.
    """
    return [
        ("QDRANT_URL", _present("QDRANT_URL")),
        ("QDRANT_API_KEY", _present("QDRANT_API_KEY")),
        ("VOYAGE_API_KEY", bool(voyage_api_key())),
        ("MISTRAL_AI_STUDIO_KEY", bool(mistral_api_key())),
    ]


def missing_required_secrets() -> List[str]:
    """Names of required secrets that are unset."""
    return [name for name, ok in required_secret_status() if not ok]


def validate_cloud_runtime_env() -> None:
    """
    Raise ``RuntimeError`` with a clear message when cloud demo secrets are missing.

    Intended for Chainlit / Spaces startup so operators see which Space Secrets
    to configure, instead of an opaque downstream client failure.
    """
    missing = missing_required_secrets()
    if missing:
        lines = "\n".join(f"  - {name}" for name in missing)
        raise RuntimeError(
            "Missing required environment variables / Hugging Face Space Secrets:\n"
            f"{lines}\n\n"
            "Set these in the Space Settings → Variables and secrets "
            "(or in a local .env for development). "
            "Primary names: QDRANT_URL, QDRANT_API_KEY, VOYAGE_API_KEY, "
            "MISTRAL_AI_STUDIO_KEY. "
            "Aliases accepted: VOYAGE_AI_KEY, MISTRAL_API_KEY. "
            "See README.md → Hugging Face Spaces deployment."
        )

    # Soft guidance when stack knobs drift from the cloud demo defaults.
    retrieval_mode = os.getenv("RETRIEVAL_MODE", "dense").strip().lower()
    embedding = os.getenv("EMBEDDING_PROVIDER", "voyage").strip().lower()
    reranker = os.getenv("RERANKER_PROVIDER", "voyage").strip().lower()
    if retrieval_mode != "dense" or embedding != "voyage" or reranker != "voyage":
        # Do not fail — local hybrid experiments remain valid — but Spaces
        # Dockerfile sets these defaults intentionally.
        pass
