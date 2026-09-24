"""
tests/test_runtime_env.py
=========================
Unit tests for cloud runtime secret validation (no network).
"""

from __future__ import annotations

import pytest

from src.runtime_env import (
    missing_required_secrets,
    mistral_api_key,
    validate_cloud_runtime_env,
    voyage_api_key,
)


def test_validate_cloud_runtime_env_fails_with_clear_message(monkeypatch: pytest.MonkeyPatch) -> None:
    for key in (
        "QDRANT_URL",
        "QDRANT_API_KEY",
        "VOYAGE_API_KEY",
        "VOYAGE_AI_KEY",
        "MISTRAL_AI_STUDIO_KEY",
        "MISTRAL_API_KEY",
    ):
        monkeypatch.delenv(key, raising=False)

    with pytest.raises(RuntimeError) as exc:
        validate_cloud_runtime_env()

    message = str(exc.value)
    assert "Missing required environment variables" in message
    assert "QDRANT_URL" in message
    assert "QDRANT_API_KEY" in message
    assert "VOYAGE_API_KEY" in message
    assert "MISTRAL_AI_STUDIO_KEY" in message
    assert "Space Secrets" in message


def test_validate_passes_when_all_secrets_set(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("QDRANT_URL", "https://example.cloud.qdrant.io")
    monkeypatch.setenv("QDRANT_API_KEY", "qdrant-test")
    monkeypatch.setenv("VOYAGE_API_KEY", "voyage-test")
    monkeypatch.setenv("MISTRAL_AI_STUDIO_KEY", "mistral-test")
    validate_cloud_runtime_env()  # should not raise


def test_aliases_for_mistral_and_voyage(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("MISTRAL_AI_STUDIO_KEY", raising=False)
    monkeypatch.delenv("VOYAGE_API_KEY", raising=False)
    monkeypatch.setenv("MISTRAL_API_KEY", "alias-mistral")
    monkeypatch.setenv("VOYAGE_AI_KEY", "alias-voyage")
    assert mistral_api_key() == "alias-mistral"
    assert voyage_api_key() == "alias-voyage"


def test_missing_required_secrets_lists_only_unset(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("QDRANT_URL", "https://example.cloud.qdrant.io")
    monkeypatch.setenv("QDRANT_API_KEY", "qdrant-test")
    monkeypatch.delenv("VOYAGE_API_KEY", raising=False)
    monkeypatch.delenv("VOYAGE_AI_KEY", raising=False)
    monkeypatch.delenv("MISTRAL_AI_STUDIO_KEY", raising=False)
    monkeypatch.delenv("MISTRAL_API_KEY", raising=False)
    assert missing_required_secrets() == ["VOYAGE_API_KEY", "MISTRAL_AI_STUDIO_KEY"]
