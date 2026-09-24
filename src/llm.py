"""
src/llm.py
==========
Shared chat-LLM factory for generation and (optionally) grading.

Uses the same provider resolution and environment variables as the existing
agent stack. Credentials are never hardcoded — they must come from the
environment / ``.env``.
"""

from __future__ import annotations

import logging
import os
from typing import Any

logger = logging.getLogger("rag.llm")

try:
    from config.settings import AZURE_OPENAI_API_VERSION
except ImportError:
    AZURE_OPENAI_API_VERSION = os.getenv("AZURE_OPENAI_API_VERSION", "2024-12-01-preview")

_LLM_REQUEST_TIMEOUT: float = float(os.getenv("LLM_REQUEST_TIMEOUT_SECONDS", "90"))
_LLM_MAX_RETRIES: int = int(os.getenv("LLM_MAX_RETRIES", "2"))


def resolve_llm_provider() -> str:
    """
    Return the active LLM provider name without exposing credentials.

    Mirrors the resolution order used by ``build_chat_llm``.
    """
    override = os.getenv("LLM_PROVIDER", "").strip().lower()
    if override:
        return override
    if os.getenv("AZURE_OPENAI_API_KEY"):
        return "azure"
    if os.getenv("OPENAI_API_KEY"):
        return "openai"
    if os.getenv("GROQ_API_KEY"):
        return "groq"
    if os.getenv("MISTRAL_AI_STUDIO_KEY") or os.getenv("MISTRAL_API_KEY"):
        return "mistral"
    return "unconfigured"


def resolve_llm_model(provider: str | None = None) -> str:
    """Return the configured model / deployment name for the active provider."""
    provider = (provider or resolve_llm_provider()).lower()
    if provider == "mistral":
        return os.getenv("MISTRAL_MODEL", "ministral-14b-latest")
    if provider == "openai":
        return os.getenv("OPENAI_CHAT_MODEL", "gpt-4o-mini")
    if provider == "groq":
        return os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")
    if provider == "azure":
        return (
            os.getenv("AZURE_OPENAI_CHAT_DEPLOYMENT", "")
            or os.getenv("AZURE_DEPLOYMENT_NAME_4DOT1_MINI", "")
            or os.getenv("AZURE_DEPLOYMENT_NAME_4DOT1", "")
            or "azure-chat-deployment"
        )
    return "unknown"


def _build_azure_llm(azure_key: str, temperature: float) -> Any:
    from langchain_openai import AzureChatOpenAI

    deployment = (
        os.getenv("AZURE_OPENAI_CHAT_DEPLOYMENT", "")
        or os.getenv("AZURE_DEPLOYMENT_NAME_4DOT1_MINI", "")
        or os.getenv("AZURE_DEPLOYMENT_NAME_4DOT1", "")
    )
    endpoint = os.getenv("AZURE_OPENAI_ENDPOINT", "")
    if not endpoint:
        raise RuntimeError(
            "AZURE_OPENAI_ENDPOINT must be set when using Azure OpenAI. "
            "Add it to your .env file."
        )
    if not deployment:
        raise RuntimeError(
            "AZURE deployment name is missing. Set one of: "
            "AZURE_OPENAI_CHAT_DEPLOYMENT, AZURE_DEPLOYMENT_NAME_4DOT1_MINI, "
            "or AZURE_DEPLOYMENT_NAME_4DOT1 in .env."
        )
    logger.info(
        "LLM client: AzureChatOpenAI | deployment=%s | api_version=%s",
        deployment,
        AZURE_OPENAI_API_VERSION,
    )
    return AzureChatOpenAI(
        azure_deployment=deployment,
        azure_endpoint=endpoint,
        api_key=azure_key,  # type: ignore[arg-type]
        api_version=AZURE_OPENAI_API_VERSION,
        temperature=temperature,
        request_timeout=_LLM_REQUEST_TIMEOUT,
        max_retries=_LLM_MAX_RETRIES,
    )


def _build_openai_llm(openai_key: str, temperature: float) -> Any:
    from langchain_openai import ChatOpenAI

    model = os.getenv("OPENAI_CHAT_MODEL", "gpt-4o-mini")
    logger.info("LLM client: ChatOpenAI | model=%s", model)
    return ChatOpenAI(
        model=model,
        api_key=openai_key,  # type: ignore[arg-type]
        temperature=temperature,
        request_timeout=_LLM_REQUEST_TIMEOUT,
        max_retries=_LLM_MAX_RETRIES,
    )


def _build_groq_llm(groq_key: str, temperature: float) -> Any:
    from langchain_groq import ChatGroq

    model = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")
    logger.info("LLM client: ChatGroq | model=%s", model)
    return ChatGroq(
        model=model,
        api_key=groq_key,  # type: ignore[arg-type]
        temperature=temperature,
        timeout=_LLM_REQUEST_TIMEOUT,
        max_retries=_LLM_MAX_RETRIES,
    )


def _build_mistral_llm(mistral_key: str, temperature: float) -> Any:
    from langchain_mistralai import ChatMistralAI

    model = os.getenv("MISTRAL_MODEL", "ministral-14b-latest")
    logger.info("LLM client: ChatMistralAI | model=%s", model)
    return ChatMistralAI(
        model=model,
        api_key=mistral_key,  # type: ignore[arg-type]
        temperature=temperature,
        timeout=_LLM_REQUEST_TIMEOUT,
        max_retries=_LLM_MAX_RETRIES,
    )


def build_chat_llm(temperature: float = 0.0) -> Any:
    """
    Construct a ChatModel for the active LLM provider.

    Resolution order:
      0. ``LLM_PROVIDER`` set to azure|openai|groq|mistral → force that provider
      1. ``AZURE_OPENAI_API_KEY``
      2. ``OPENAI_API_KEY``
      3. ``GROQ_API_KEY``
      4. ``MISTRAL_AI_STUDIO_KEY``

    Raises:
        RuntimeError: If no credentials / unknown provider.
    """
    provider_override = os.getenv("LLM_PROVIDER", "").strip().lower()
    azure_key = os.getenv("AZURE_OPENAI_API_KEY", "")
    openai_key = os.getenv("OPENAI_API_KEY", "")
    groq_key = os.getenv("GROQ_API_KEY", "")
    # Primary project name; MISTRAL_API_KEY accepted as Spaces-friendly alias.
    mistral_key = (
        os.getenv("MISTRAL_AI_STUDIO_KEY", "").strip()
        or os.getenv("MISTRAL_API_KEY", "").strip()
    )

    builders = {
        "azure": azure_key,
        "openai": openai_key,
        "groq": groq_key,
        "mistral": mistral_key,
    }
    if provider_override:
        if provider_override not in builders:
            raise RuntimeError(
                f"Unknown LLM_PROVIDER={provider_override!r}. "
                "Use 'azure', 'openai', 'groq', or 'mistral'."
            )
        if not builders[provider_override]:
            raise RuntimeError(
                f"LLM_PROVIDER={provider_override!r} but its API key env var "
                "is not set. Add it to your .env file "
                "(for Mistral: MISTRAL_AI_STUDIO_KEY or MISTRAL_API_KEY)."
            )
        if provider_override == "azure":
            return _build_azure_llm(azure_key, temperature)
        if provider_override == "openai":
            return _build_openai_llm(openai_key, temperature)
        if provider_override == "groq":
            return _build_groq_llm(groq_key, temperature)
        return _build_mistral_llm(mistral_key, temperature)

    if azure_key:
        return _build_azure_llm(azure_key, temperature)
    if openai_key:
        return _build_openai_llm(openai_key, temperature)
    if groq_key:
        return _build_groq_llm(groq_key, temperature)
    if mistral_key:
        return _build_mistral_llm(mistral_key, temperature)

    raise RuntimeError(
        "No LLM credentials found. Set OPENAI_API_KEY, "
        "AZURE_OPENAI_API_KEY + AZURE_OPENAI_ENDPOINT, GROQ_API_KEY, "
        "MISTRAL_AI_STUDIO_KEY, or MISTRAL_API_KEY in your environment or .env file."
    )
