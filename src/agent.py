"""
src/agent.py
============
Multi-Agent Corrective RAG Platform — Phase 3
Agentic Control Flow: LangGraph StateGraph over HybridRetriever

Architecture Overview:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
 User Query + optional Filters
        │
        ▼
 ┌─────────────────┐
 │  retrieve_node  │  HybridRetriever.retrieve() → top-N reranked chunks
 └────────┬────────┘
          │  documents: list[dict]
          ▼
 ┌──────────────────────────┐
 │  grade_documents_node    │  LLM structured output → is_relevant per chunk
 └────────────┬─────────────┘
              │  filtered_documents: list[dict]
              ▼
      ┌───────┴────────┐
      │ should_generate│  conditional edge
      └───┬────────┬───┘
          │        │
  non-empty        empty
          │        │
          ▼        ▼
 ┌──────────────┐  ┌───────────────┐
 │ generate_node│  │ fallback_node │  logs warning + reformulates query
 └──────────────┘  └───────────────┘
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

LLM Client Selection:
────────────────────
Priority order (highest → lowest):
  1. AZURE_OPENAI_API_KEY set  →  AzureChatOpenAI
  2. OPENAI_API_KEY set        →  ChatOpenAI
  3. Neither set               →  RuntimeError at build time

Azure env vars required:
  AZURE_OPENAI_API_KEY, AZURE_OPENAI_ENDPOINT,
  AZURE_OPENAI_CHAT_DEPLOYMENT  (default: "gpt-4o-mini"),
  AZURE_OPENAI_API_VERSION      (default from config.settings)

OpenAI env vars required:
  OPENAI_API_KEY
  OPENAI_CHAT_MODEL  (default: "gpt-4o-mini")
"""

# ─── Standard Library ─────────────────────────────────────────────────────────
import atexit
import asyncio
import logging
import os
import re
from typing import Any, Dict, List, Optional, Set

# ─── Third-Party ──────────────────────────────────────────────────────────────
from dotenv import load_dotenv
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel, Field
from typing_extensions import TypedDict

# ─── Internal ─────────────────────────────────────────────────────────────────
from src.retrieval import HybridRetriever, RetrievedChunk

# ─────────────────────────────────────────────────────────────────────────────
# 0.  Bootstrap
# ─────────────────────────────────────────────────────────────────────────────

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    datefmt="%Y-%m-%dT%H:%M:%S",
)
logger = logging.getLogger("rag.agent")

# Reduce noisy network/model-probing logs while preserving warnings/errors.
for _name in ("httpx", "openai", "huggingface_hub", "urllib3", "transformers"):
    logging.getLogger(_name).setLevel(logging.WARNING)

# ─────────────────────────────────────────────────────────────────────────────
# 1.  Configuration constants
# ─────────────────────────────────────────────────────────────────────────────

try:
    from config.settings import AZURE_OPENAI_API_VERSION
except ImportError:
    AZURE_OPENAI_API_VERSION = os.getenv("AZURE_OPENAI_API_VERSION", "2024-12-01-preview")

# Default retrieval hyper-parameters
_DEFAULT_TOP_K: int = 20
_DEFAULT_RERANK_TOP_N: int = 10
_LLM_REQUEST_TIMEOUT: float = float(os.getenv("LLM_REQUEST_TIMEOUT_SECONDS", "90"))
_LLM_MAX_RETRIES: int = int(os.getenv("LLM_MAX_RETRIES", "2"))

# ─────────────────────────────────────────────────────────────────────────────
# 2.  LLM Client Factory
# ─────────────────────────────────────────────────────────────────────────────


def _build_azure_llm(azure_key: str, temperature: float) -> Any:
    """Construct an ``AzureChatOpenAI`` client. See ``_build_llm`` for env vars."""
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
    """Construct a ``ChatOpenAI`` client. See ``_build_llm`` for env vars."""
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
    """
    Construct a ``ChatGroq`` client for A/B-testing the pipeline against a
    Groq-hosted open-source model. See ``_build_llm`` for env vars.

    NOTE: Groq's hosted model lineup changes over time and varies by account
    — verify ``GROQ_MODEL`` against your account's available models
    (``GET https://api.groq.com/openai/v1/models``) before relying on the
    default. As of this writing, ``openai/gpt-oss-120b`` (OpenAI's 120B
    open-weight model) is the strongest general-purpose model available.
    """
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
    """Construct a Mistral client using the validated free-tier model."""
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


def _build_llm(temperature: float = 0.0) -> Any:
    """
    Construct a ChatModel instance for the active LLM provider.

    Resolution order:
        0. ``LLM_PROVIDER`` env var explicitly set to ``"azure"``, ``"openai"``,
            ``"groq"``, or ``"mistral"`` → forces that provider (raises if its credentials are
         missing). This is the intended way to A/B-test the pipeline against
         a Groq-hosted open-source model without disturbing whichever
         Azure/OpenAI credentials are already configured — e.g. run the eval
         once with ``LLM_PROVIDER`` unset (default provider) and once with
         ``LLM_PROVIDER=groq`` set, then diff the two result JSONs.
      1. ``AZURE_OPENAI_API_KEY`` present  →  ``AzureChatOpenAI``
      2. ``OPENAI_API_KEY`` present        →  ``ChatOpenAI``
      3. ``GROQ_API_KEY`` present          →  ``ChatGroq``
    4. ``MISTRAL_AI_STUDIO_KEY`` present →  ``ChatMistralAI``
    5. None present                      →  ``RuntimeError``

    Azure configuration is read from:
      ``AZURE_OPENAI_API_KEY``, ``AZURE_OPENAI_ENDPOINT``,
      ``AZURE_OPENAI_CHAT_DEPLOYMENT``  (default: ``"gpt-4o-mini"``),
      ``AZURE_OPENAI_API_VERSION``      (from config.settings or env).

    OpenAI configuration is read from:
      ``OPENAI_API_KEY``,
      ``OPENAI_CHAT_MODEL``  (default: ``"gpt-4o-mini"``).

    Groq configuration is read from:
      ``GROQ_API_KEY``,
      ``GROQ_MODEL``  (default: ``"openai/gpt-oss-120b"``).
      Get a key at https://console.groq.com — put it in your local ``.env``
      file as ``GROQ_API_KEY=...``. Never hardcode it in source or commit it.

        Mistral configuration is read from:
            ``MISTRAL_AI_STUDIO_KEY``,
            ``MISTRAL_MODEL``  (default: ``"ministral-14b-latest"``).

    Args:
        temperature: Sampling temperature forwarded to the model.  Use 0.0
                     for deterministic grading and generation.

    Returns:
        A ``langchain_core.language_models.BaseChatModel`` instance.

    Raises:
        RuntimeError: If ``LLM_PROVIDER`` names an unknown/uncredentialed
                      provider, or if no credentials are found at all.
    """
    provider_override = os.getenv("LLM_PROVIDER", "").strip().lower()
    azure_key = os.getenv("AZURE_OPENAI_API_KEY", "")
    openai_key = os.getenv("OPENAI_API_KEY", "")
    groq_key = os.getenv("GROQ_API_KEY", "")
    mistral_key = os.getenv("MISTRAL_AI_STUDIO_KEY", "")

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
                "is not set. Add it to your .env file."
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
        "No LLM credentials found. Set OPENAI_API_KEY (standard OpenAI), "
        "AZURE_OPENAI_API_KEY + AZURE_OPENAI_ENDPOINT (Azure OpenAI), or "
        "GROQ_API_KEY (Groq-hosted open-source models), or "
        "MISTRAL_AI_STUDIO_KEY (Mistral) in your environment or .env file."
    )


# ─────────────────────────────────────────────────────────────────────────────
# 3.  Graph State
# ─────────────────────────────────────────────────────────────────────────────


class AgentState(TypedDict):
    """
    Shared mutable state threaded through every node of the LangGraph.

    Fields:
        question            The raw user query string.
        documents           Raw list of chunk payloads returned by the
                            retriever.  Each element is a dict with keys:
                            ``chunk_id``, ``text``, ``metadata``,
                            ``rerank_score``, ``rrf_score``.
        filtered_documents  Subset of ``documents`` that passed the LLM
                            relevance grader.  Populated by
                            ``grade_documents_node``.
        generation          Final answer string produced by ``generate_node``,
                            or a placeholder message from ``fallback_node``.
        retry_count         Number of times the graph has attempted retrieval.
                            Incremented by ``fallback_node`` to enable future
                            looping / query-reformulation logic.
        safety_valve_triggered
                            True when ``grade_documents_node``'s zero-results
                            safety valve fired (i.e. the LLM grader pruned
                            every candidate and the top-3 pre-filter chunks
                            were substituted instead).  Used purely for
                            observability/metrics — not consumed by routing.
        multi_year_recovered_years
                            Fiscal years (as strings) that ``grade_documents_node``'s
                            multi-year coverage guardrail had to re-admit after
                            the grader pruned every retrieved chunk for that
                            year.  Empty list when the guardrail did not fire.
                            Used purely for observability/metrics.
    """

    question: str
    documents: List[Dict[str, Any]]
    filtered_documents: List[Dict[str, Any]]
    generation: str
    retry_count: int
    safety_valve_triggered: bool
    multi_year_recovered_years: List[str]
    _filters: Optional[Dict[str, Any]]
    _top_k: int
    _rerank_top_n: int


# ─────────────────────────────────────────────────────────────────────────────
# 4.  Pydantic Grading Schema
# ─────────────────────────────────────────────────────────────────────────────


class DocumentGrade(BaseModel):
    """
    Structured output schema for the relevance grader LLM call.

    The LLM is asked to decide, for a single (question, passage) pair,
    whether the passage is relevant enough to be used in answer synthesis.

    Attributes:
        is_relevant: True if the passage directly addresses the question.
        reasoning:   One-sentence explanation supporting the decision.
                     Used for debugging and audit trails.
    """

    is_relevant: bool = Field(
        ...,
        description=(
            "True if the passage contains information directly relevant to "
            "answering the question; False otherwise."
        ),
    )
    reasoning: str = Field(
        ...,
        description=(
            "A concise one-sentence explanation of why the passage is or "
            "is not relevant to the question."
        ),
    )


# ─────────────────────────────────────────────────────────────────────────────
# 5.  Helper: chunk → serialisable dict
# ─────────────────────────────────────────────────────────────────────────────


def _chunk_to_dict(chunk: RetrievedChunk) -> Dict[str, Any]:
    """
    Convert a ``RetrievedChunk`` dataclass to a plain dict suitable for
    storage in ``AgentState.documents`` and JSON serialisation.

    Args:
        chunk: A ``RetrievedChunk`` returned by ``HybridRetriever.retrieve``.

    Returns:
        Dict with keys: ``chunk_id``, ``text``, ``metadata``,
        ``dense_score``, ``sparse_score``, ``rrf_score``, ``rerank_score``.
    """
    return {
        "chunk_id": chunk.chunk_id,
        "text": chunk.text,
        "metadata": dict(chunk.metadata),
        "dense_score": chunk.dense_score,
        "sparse_score": chunk.sparse_score,
        "rrf_score": chunk.rrf_score,
        "rerank_score": chunk.rerank_score,
    }


# ─────────────────────────────────────────────────────────────────────────────
# 6.  Node Implementations
# ─────────────────────────────────────────────────────────────────────────────

# A module-level singleton retriever is reused across calls to avoid
# reloading sentence-transformer models on every graph invocation.
_retriever: Optional[HybridRetriever] = None


def _get_retriever() -> HybridRetriever:
    """
    Return the module-level ``HybridRetriever`` singleton, initialising it
    on the first call.  Subsequent calls return the cached instance.

    Returns:
        An initialised ``HybridRetriever`` instance.
    """
    global _retriever
    if _retriever is None:
        logger.info("Initialising HybridRetriever singleton …")
        _retriever = HybridRetriever()
        logger.info("HybridRetriever ready.")
    return _retriever


def _shutdown_resources() -> None:
    """Best-effort cleanup invoked before interpreter teardown."""
    global _retriever
    if _retriever is not None:
        try:
            _retriever.close()
        except Exception as exc:
            logger.debug("Retriever shutdown skipped: %s", exc)
        _retriever = None


atexit.register(_shutdown_resources)


# Known ticker aliases — maps every common name/alias to the canonical ticker
# stored in Qdrant chunk metadata.  Extend this dict as new companies are added.
_COMPANY_TICKER_MAP: Dict[str, str] = {
    # Intel
    "intel": "INTC",
    "intc": "INTC",
    # NVIDIA
    "nvidia": "NVDA",
    "nvda": "NVDA",
    # Boeing
    "boeing": "BA",
    "ba": "BA",
    # JPMorgan
    "jpmorgan": "JPM",
    "jp morgan": "JPM",
    "jpm": "JPM",
}


def _extract_query_filters(query: str) -> Optional[Dict[str, Any]]:
    """
    Best-effort extraction of metadata filters from the query text.

    Looks for a company name / ticker → ``company_ticker``.  A filter is
    only applied when exactly one company is identified.  If the query spans
    multiple companies (e.g. a comparison query) no filter is applied so the
    retriever can cast a wide net — the grader and RRF fusion handle relevance.

    Returns None when no unambiguous single-company signal is found.
    """
    lower = query.lower()
    matched_tickers = {
        ticker
        for name, ticker in _COMPANY_TICKER_MAP.items()
        if name in lower
    }
    if len(matched_tickers) == 1:
        return {"company_ticker": next(iter(matched_tickers))}
    # Zero or multiple companies → no filter
    return None


async def query_understanding_node(state: AgentState) -> Dict[str, Any]:
    """
    Graph node — Query Understanding.

    Extracts metadata filters (company ticker) from the query text and
    injects them into ``state["_filters"]`` **only when the caller has not
    already supplied filters**.  This preserves explicit caller overrides
    while ensuring unfiltered agent calls benefit from company-scoping.

    State reads:  ``question``, ``_filters``
    State writes: ``_filters``  (conditionally)
    """
    question: str = state["question"]
    existing_filters: Optional[Dict[str, Any]] = state.get("_filters")

    if existing_filters is not None:
        logger.info(
            "query_understanding_node | caller-supplied filters=%s — skipping extraction",
            existing_filters,
        )
        return {}

    inferred = _extract_query_filters(question)
    logger.info(
        "query_understanding_node | question=%r → inferred filters=%s",
        question[:80],
        inferred,
    )
    return {"_filters": inferred}


async def retrieve_node(state: AgentState) -> Dict[str, Any]:
    """
    Graph node — Hybrid Retrieval.

    Calls ``HybridRetriever.retrieve()`` (Dense ∥ Sparse → RRF →
    Cross-Encoder) to fetch the top reranked passages for the question.

    Filters are expected to be injected into the state by the caller via
    the ``__config__`` configurable key ``"filters"`` (see ``run_agent``).
    When no configurable is present, filtering is skipped.

    State reads:  ``question``
    State writes: ``documents``

    Args:
        state: Current ``AgentState``.

    Returns:
        Partial state dict with ``documents`` populated.
    """
    question: str = state["question"]
    # Filters are passed through RunnableConfig configurable; if not present,
    # we default to None (no filtering).
    filters: Optional[Dict[str, Any]] = state.get("_filters")
    top_k: int = int(state.get("_top_k", _DEFAULT_TOP_K))
    rerank_top_n: int = int(state.get("_rerank_top_n", _DEFAULT_RERANK_TOP_N))

    logger.info(
        "retrieve_node | question=%r | filters=%s | top_k=%d | rerank_top_n=%d",
        question[:80],
        filters,
        top_k,
        rerank_top_n,
    )

    retriever = _get_retriever()
    chunks: List[RetrievedChunk] = await retriever.retrieve(
        query=question,
        top_k=top_k,
        rerank_top_n=rerank_top_n,
        filters=filters,
    )

    documents = [_chunk_to_dict(c) for c in chunks]
    logger.info("retrieve_node | fetched %d documents", len(documents))
    return {"documents": documents}


# Matches explicit 4-digit fiscal years referenced in a query (e.g. "2024").
_YEAR_RE = re.compile(r"\b(20\d{2})\b")

# Matches year ranges expressed as "2023-2025", "2023 to 2025", "2023 through
# 2025", using a hyphen/en-dash/em-dash or the words "to"/"through".
_YEAR_RANGE_RE = re.compile(r"\b(20\d{2})\s*(?:-|\u2013|\u2014|to|through)\s*(20\d{2})\b", re.IGNORECASE)


def _extract_query_years(query: str) -> Set[str]:
    """
    Best-effort extraction of the fiscal years a query references, used only
    by ``grade_documents_node``'s multi-year coverage guardrail (see below).

    Handles both explicit year lists ("2023, 2024, 2025 and 2026") and
    ranges ("from 2023 to 2025", "2023-2025") by expanding the range
    inclusively, capped at a 6-year span to avoid runaway matches on
    unrelated numbers.

    Args:
        query: The raw user question.

    Returns:
        Set of 4-digit year strings (e.g. ``{"2023", "2024", "2025"}``).
        Empty set if no years are found.
    """
    years: Set[str] = set()
    for start_str, end_str in _YEAR_RANGE_RE.findall(query):
        start, end = int(start_str), int(end_str)
        if start <= end and (end - start) <= 6:
            years.update(str(y) for y in range(start, end + 1))
    years.update(_YEAR_RE.findall(query))
    return years


def _recover_missing_year_chunks(
    question: str,
    documents: List[Dict[str, Any]],
    filtered: List[Dict[str, Any]],
) -> List[str]:
    """
    Guardrail — multi-year coverage recovery (filter stage only).

    WHY THIS EXISTS (do not delete as "dead code"): ``grade_documents_node``
    grades each chunk in complete isolation — every chunk gets its own
    independent LLM call with no visibility into the other candidates. On
    multi-year / trend questions this means the grader for an older filing's
    chunk can decide "this is superseded" or otherwise discard it, even
    though the newer filing's chunk it implicitly assumes will "cover" that
    year was graded separately and may not have survived either — collapsing
    a query that should cite every requested year down to just one. Root
    cause identified in golden_eval_2026-09-03.md (Corrective LLM
    over-pruning, e.g. Q3 NVIDIA segment revenues: FY2023-26 requested, only
    FY2026 kept).

    To fix this without touching retrieval/ranking, we cross-check the
    grader's output against the *pre-filter* candidate pool: for every
    fiscal year explicitly referenced by the query, if no kept chunk covers
    that year but the retrieval pool *did* surface a candidate for it, we
    re-admit the best (highest ``rerank_score``) candidate for that year.
    This only restores years the grader actively dropped — it never invents
    a year retrieval never found.

    Company-scoping guard (added after analyzing golden_eval_2026-09-03.md
    Q12 "Boeing CapEx vs. NVIDIA R&D"): recovery is restricted to queries
    that name exactly ONE company (via ``_extract_query_filters`` — the same
    single-company heuristic ``query_understanding_node`` already relies on).
    Q12 showed that matching on ``fiscal_year`` alone, with no company scope,
    can re-admit the WRONG company's chunk for a "missing" year — e.g. the
    question needed Boeing's FY2025 chunk, but the guardrail pulled in
    NVIDIA's FY2025 chunk instead merely because it shared the year label,
    adding noise without closing the real gap. Multi-company comparison
    queries (years-per-company == 1, e.g. "X vs Y in 2025") are exactly the
    "Lack of Horizontal Query Deconstruction" root cause (a retrieval-stage
    issue, out of scope here) — so we deliberately do NOT attempt recovery
    for them and leave that gap to be solved on the retrieval side.

    Minimum-year-count guard (added after analyzing a follow-up eval run,
    Q4 "JPMorgan NII in 2025 ... compared to 2024"): a query can mention
    exactly two years — one target year plus one comparison-baseline year
    ("in 2025 ... compared to 2024") — without actually needing a second
    document. SEC filings routinely include 1-2 prior years of comparative
    data in their own tables (this is the same "historical/comparative
    data" case the grader system prompt already handles), so a bare 2-year
    mention is NOT reliable evidence of a genuine multi-document trend
    question. Every confirmed genuine multi-year trend query in the golden
    set (Q3, Q6, Q7, Q9, Q10) references 3+ distinct fiscal years (via an
    explicit list or an expanded range). We therefore only trigger recovery
    at 3+ distinct years, which fixed Q4's false-positive recovery of
    jpm-2024 without affecting any of those confirmed wins.

    Mutates ``filtered`` in place by appending recovered chunks.

    Args:
        question: The raw user question.
        documents: Full pre-filter candidate pool.
        filtered: Chunks that survived grading (and any prior recovery);
            mutated in place.

    Returns:
        Sorted list of fiscal-year strings that were re-admitted (empty if
        the guardrail did not need to fire).
    """
    requested_years = _extract_query_years(question)
    if len(requested_years) < 3 or not documents:
        return []

    # Only recover for unambiguous single-entity temporal-trend questions —
    # see "Company-scoping guard" above. Multi-company comparisons return
    # None from `_extract_query_filters` and are skipped entirely.
    query_filters = _extract_query_filters(question)
    if query_filters is None:
        return []
    target_ticker = query_filters["company_ticker"]

    kept_years = {
        doc.get("metadata", {}).get("fiscal_year")
        for doc in filtered
        if doc.get("metadata", {}).get("company_ticker") == target_ticker
    }
    kept_chunk_ids = {doc["chunk_id"] for doc in filtered}
    recovered_years: List[str] = []

    for year in sorted(requested_years):
        if year in kept_years:
            continue
        year_candidates = [
            doc
            for doc in documents
            if doc.get("metadata", {}).get("fiscal_year") == year
            and doc.get("metadata", {}).get("company_ticker") == target_ticker
        ]
        if not year_candidates:
            # Retrieval never surfaced this year (for this company) at all —
            # that's a retrieval-stage gap, not something the filter can fix.
            continue
        best = max(year_candidates, key=lambda d: d.get("rerank_score") or 0.0)
        if best["chunk_id"] in kept_chunk_ids:
            continue
        recovered = dict(best)
        recovered["grade_reasoning"] = (
            f"MULTI_YEAR_GUARDRAIL: grader pruned every retrieved "
            f"{target_ticker} chunk for FY{year} even though the question "
            f"references multiple fiscal years; re-admitted the top "
            f"cross-encoder-ranked {target_ticker} FY{year} chunk so this "
            f"year's data is not silently dropped."
        )
        filtered.append(recovered)
        kept_chunk_ids.add(best["chunk_id"])
        recovered_years.append(year)

    if recovered_years:
        logger.warning(
            "grade_documents_node | MULTI-YEAR COVERAGE GUARDRAIL TRIGGERED | "
            "re-admitted %d chunk(s) for fiscal year(s) %s pruned by the "
            "grader for question=%r",
            len(recovered_years),
            recovered_years,
            question[:80],
        )
    return recovered_years


def _apply_zero_result_safety_valve(
    question: str,
    documents: List[Dict[str, Any]],
    filtered: List[Dict[str, Any]],
) -> bool:
    """
    Safety valve — never let the grader prune ALL candidates to zero.

    WHY THIS EXISTS (do not delete as "dead code"): the LLM grader is a
    heuristic and can be overly conservative — e.g. rejecting every chunk
    because it fixates on a mismatched table header year even when the
    question is answerable from the body of the retrieved passages. When
    that happens, ``filtered_documents`` comes out empty and
    ``should_generate`` would route to ``fallback_node``, producing a "no
    answer" response even though the cross-encoder-ranked retrieval pool
    contained relevant material. To avoid throwing away a perfectly good
    answer, if grading (plus multi-year recovery) still zeroes out every
    candidate, we bypass the grader for this query and forward the top-3
    pre-filter chunks (by cross-encoder ``rerank_score``, descending)
    straight to ``generate_node`` instead of ``fallback_node``. This only
    fires when grading yields literally 0 kept chunks — it does not mask
    partial/legitimate filtering.

    Mutates ``filtered`` in place by appending the recovered top-3 chunks.

    Args:
        question: The raw user question.
        documents: Full pre-filter candidate pool.
        filtered: Chunks that survived grading (and any prior recovery);
            mutated in place.

    Returns:
        True if the safety valve fired, False otherwise.
    """
    if not (documents and not filtered):
        return False

    top_n = sorted(documents, key=lambda d: d.get("rerank_score") or 0.0, reverse=True)[:3]
    for doc in top_n:
        doc_with_grade = dict(doc)
        doc_with_grade["grade_reasoning"] = (
            "SAFETY_VALVE: bypassed relevance grader — all candidates "
            "were graded irrelevant, so the top-3 cross-encoder-ranked "
            "chunks were forwarded directly to the generator."
        )
        filtered.append(doc_with_grade)

    logger.warning(
        "grade_documents_node | SAFETY VALVE TRIGGERED | grader pruned all "
        "%d candidates to zero for question=%r | bypassing filter and "
        "forwarding top-%d chunks by rerank_score instead of routing to "
        "fallback_node",
        len(documents),
        question[:80],
        len(top_n),
    )
    return True


async def grade_documents_node(state: AgentState) -> Dict[str, Any]:
    """
    Graph node — LLM Relevance Grader.

    Evaluates each retrieved document chunk against the user question using
    the LLM's structured output capability (Pydantic ``DocumentGrade``
    schema).  Only chunks where ``is_relevant=True`` are retained.

    Grading is done in parallel: all documents are submitted to the LLM
    as independent calls and their responses are awaited together.

    State reads:  ``question``, ``documents``
    State writes: ``filtered_documents``

    Args:
        state: Current ``AgentState``.

    Returns:
        Partial state dict with ``filtered_documents`` populated.
    """
    question: str = state["question"]
    documents: List[Dict[str, Any]] = state.get("documents", [])

    logger.info(
        "grade_documents_node | grading %d documents for question=%r",
        len(documents),
        question[:80],
    )

    llm = _build_llm(temperature=0.0)
    grader_llm = llm.with_structured_output(DocumentGrade)

    grader_prompt = ChatPromptTemplate.from_messages(
        [
            (
                "system",
                "You are a precise relevance grader for a financial document Q&A system. "
                "You will be shown a user question and a passage extracted from an SEC 10-K filing. "
                "Determine whether the passage contains information that directly helps answer the question. "
                "Mark relevant even when the passage answers only part of the question. "
                "IMPORTANT — historical/comparative data: SEC filings routinely present tables whose "
                "header/title references the most recent fiscal year (e.g. 'FY2026') but whose body rows "
                "or columns also report prior-year comparatives (e.g. FY2025, FY2024, FY2023 figures) for "
                "year-over-year comparison. If the question asks about an earlier fiscal year and the "
                "passage's table body (not just its header) contains data for that earlier year, treat the "
                "passage as relevant. Do NOT mark a passage irrelevant solely because its header/title year "
                "differs from the year asked about — inspect the actual row/column values first. "
                "IMPORTANT — multi-year / trend queries: when the question spans multiple fiscal years or "
                "asks to trace a trend across years (e.g. 'from 2023 to 2025', or lists several years), you "
                "are grading each retrieved passage in isolation — you cannot see whether other passages "
                "cover the other requested years. A passage that provides data for even ONE of the "
                "requested years is relevant and must be marked True; never discard it on the assumption "
                "that a more recent filing's comparative table already covers it, since that other filing "
                "is graded separately and may not be selected. "
                "Respond with the structured schema provided.",
            ),
            (
                "human",
                "User question:\n{question}\n\n"
                "Document passage:\n{passage}\n\n"
                "Is this passage relevant to the question?",
            ),
        ]
    )

    grader_chain = grader_prompt | grader_llm

    async def _grade_all() -> List[DocumentGrade]:
        tasks = [
            grader_chain.ainvoke(
                {"question": question, "passage": doc["text"][:4000]}
            )
            for doc in documents
        ]
        return await asyncio.gather(*tasks)

    grades: List[DocumentGrade] = await _grade_all()

    filtered: List[Dict[str, Any]] = []
    for doc, grade in zip(documents, grades):
        logger.debug(
            "grade | chunk_id=%s | relevant=%s | reasoning=%s",
            doc["chunk_id"],
            grade.is_relevant,
            grade.reasoning,
        )
        if grade.is_relevant:
            doc_with_grade = dict(doc)
            doc_with_grade["grade_reasoning"] = grade.reasoning
            filtered.append(doc_with_grade)

    logger.info(
        "grade_documents_node | %d / %d documents passed grading",
        len(filtered),
        len(documents),
    )

    # Guardrails run in order: first recover any requested fiscal years the
    # (isolated, per-chunk) grader dropped, then — only if the pool is still
    # empty afterwards — fall back to the zero-result safety valve. See the
    # docstrings on each helper for the full rationale; do not remove either
    # guardrail thinking it's dead code.
    multi_year_recovered_years = _recover_missing_year_chunks(question, documents, filtered)
    safety_valve_triggered = _apply_zero_result_safety_valve(question, documents, filtered)

    return {
        "filtered_documents": filtered,
        "safety_valve_triggered": safety_valve_triggered,
        "multi_year_recovered_years": multi_year_recovered_years,
    }


async def generate_node(state: AgentState) -> Dict[str, Any]:
    """
    Graph node — Answer Synthesis.

    Synthesizes a grounded, citation-backed answer from the filtered
    document chunks.  Each citation includes the ``chunk_id``,
    ``fiscal_year``, and ``section_name`` drawn from the chunk metadata.

    State reads:  ``question``, ``filtered_documents``
    State writes: ``generation``

    Args:
        state: Current ``AgentState``.

    Returns:
        Partial state dict with ``generation`` populated as a markdown
        string containing the answer and a citations block.
    """
    question: str = state["question"]
    filtered_docs: List[Dict[str, Any]] = state.get("filtered_documents", [])

    logger.info(
        "generate_node | synthesizing answer from %d filtered documents",
        len(filtered_docs),
    )

    # Build a numbered context block with source labels
    context_parts: List[str] = []
    for i, doc in enumerate(filtered_docs, start=1):
        meta = doc.get("metadata", {})
        label = (
            f"[Source {i}] "
            f"chunk_id={doc['chunk_id']} | "
            f"fiscal_year={meta.get('fiscal_year', 'N/A')} | "
            f"section={meta.get('section_name', 'N/A')}"
        )
        context_parts.append(f"{label}\n{doc['text']}")
    context_block = "\n\n---\n\n".join(context_parts)

    generate_prompt = ChatPromptTemplate.from_messages(
        [
            (
                "system",
                "You are a senior financial analyst assistant specialising in SEC 10-K filings. "
                "Answer the user's question using ONLY the provided source passages. "
                "Be precise, quantitative where possible, and cite each source inline "
                "using its [Source N] label. "
                "At the end, include a '### Sources' section listing every cited source "
                "with its chunk_id, fiscal_year, and section_name. "
                "If the passages do not contain enough information to answer fully, "
                "state what is known and what remains unanswered.",
            ),
            (
                "human",
                "Question:\n{question}\n\n"
                "Context passages:\n{context}",
            ),
        ]
    )

    llm = _build_llm(temperature=0.0)
    chain = generate_prompt | llm | StrOutputParser()

    generation: str = await chain.ainvoke({"question": question, "context": context_block})

    logger.info("generate_node | generation length=%d chars", len(generation))
    return {"generation": generation}


def fallback_node(state: AgentState) -> Dict[str, Any]:
    """
    Graph node — Fallback / Query Reformulation Placeholder.

    Triggered when zero documents survive the relevance grader.  Logs a
    warning, increments ``retry_count`` for upstream loop logic, and sets
    ``generation`` to a structured "no results" message.

    In future iterations this node can be extended to:
      • Rewrite the query using the LLM and route back to ``retrieve_node``.
      • Broaden the metadata filters (e.g., remove fiscal_year constraint).
      • Escalate to a human-in-the-loop checkpoint.

    State reads:  ``question``, ``retry_count``
    State writes: ``generation``, ``retry_count``

    Args:
        state: Current ``AgentState``.

    Returns:
        Partial state dict with ``generation`` and incremented
        ``retry_count``.
    """
    question: str = state["question"]
    retry_count: int = state.get("retry_count", 0)

    logger.warning(
        "fallback_node | no relevant documents found for question=%r | "
        "retry_count=%d → %d",
        question[:80],
        retry_count,
        retry_count + 1,
    )

    generation = (
        "I was unable to find relevant information in the SEC 10-K filings "
        "to answer your question.\n\n"
        f"**Question asked:** {question}\n\n"
        "**Suggestions:**\n"
        "- Verify that the fiscal year and company filters match available data.\n"
        "- Rephrase the question with different financial terminology.\n"
        "- Broaden the scope (e.g., remove fiscal year constraints)."
    )

    return {
        "generation": generation,
        "retry_count": retry_count + 1,
    }


# ─────────────────────────────────────────────────────────────────────────────
# 7.  Conditional Routing
# ─────────────────────────────────────────────────────────────────────────────


def should_generate(state: AgentState) -> str:
    """
    Conditional edge function — determines the next node after grading.

    Routing logic:
      • ``filtered_documents`` is non-empty  →  route to ``"generate"``
      • ``filtered_documents`` is empty      →  route to ``"fallback"``

    Args:
        state: Current ``AgentState`` after ``grade_documents_node`` runs.

    Returns:
        String literal ``"generate"`` or ``"fallback"``, consumed by the
        ``StateGraph`` conditional edge as a destination node key.
    """
    if state.get("filtered_documents"):
        logger.debug("should_generate → generate")
        return "generate"
    logger.debug("should_generate → fallback (no relevant documents)")
    return "fallback"


# ─────────────────────────────────────────────────────────────────────────────
# 8.  Graph Compilation
# ─────────────────────────────────────────────────────────────────────────────


def _build_graph() -> Any:
    """
    Construct and compile the corrective RAG ``StateGraph``.

    Graph topology:
      START → retrieve → grade → (should_generate) → generate → END
                                                   ↘ fallback  → END

    Returns:
        A compiled LangGraph ``CompiledGraph`` (``Runnable``).
    """
    builder: StateGraph = StateGraph(AgentState)

    # ── Register nodes ─────────────────────────────────────────────────────
    builder.add_node("understand", query_understanding_node)
    builder.add_node("retrieve", retrieve_node)
    builder.add_node("grade", grade_documents_node)
    builder.add_node("generate", generate_node)
    builder.add_node("fallback", fallback_node)

    # ── Define edges ───────────────────────────────────────────────────────
    builder.add_edge(START, "understand")
    builder.add_edge("understand", "retrieve")
    builder.add_edge("retrieve", "grade")
    builder.add_conditional_edges(
        "grade",
        should_generate,
        {
            "generate": "generate",
            "fallback": "fallback",
        },
    )
    builder.add_edge("generate", END)
    builder.add_edge("fallback", END)

    graph = builder.compile()
    logger.info("Corrective RAG StateGraph compiled successfully.")
    return graph


# Module-level compiled graph singleton
_graph: Optional[Any] = None


def _get_graph() -> Any:
    """
    Return the module-level compiled ``StateGraph`` singleton.

    The graph is compiled on first access and cached for subsequent calls,
    avoiding repeated compilation overhead.

    Returns:
        Compiled LangGraph ``CompiledGraph`` instance.
    """
    global _graph
    if _graph is None:
        _graph = _build_graph()
    return _graph


# ─────────────────────────────────────────────────────────────────────────────
# 9.  Public Async Entry-Point
# ─────────────────────────────────────────────────────────────────────────────


async def run_agent(
    query: str,
    filters: Optional[Dict[str, Any]] = None,
    top_k: int = _DEFAULT_TOP_K,
    rerank_top_n: int = _DEFAULT_RERANK_TOP_N,
) -> Dict[str, Any]:
    """
    Async entry-point for the Corrective RAG agentic pipeline.

    Invokes the compiled ``StateGraph`` with the supplied query and metadata
    filters, then returns the final ``AgentState`` dict containing the
    synthesized answer, source citations, and diagnostic metadata.

    Args:
        query:         Natural-language question to answer.
        filters:       Optional metadata filter dict forwarded to the
                       ``HybridRetriever``.  Example::

                         {"company_ticker": "NVDA", "fiscal_year": "2024"}

        top_k:         Number of candidates per retriever passed to the
                       ``HybridRetriever``.
        rerank_top_n:  Number of RRF-fused candidates forwarded to the
                       cross-encoder reranker.

    Returns:
        Final ``AgentState`` dict with the following keys populated:
          - ``question``            The original query.
          - ``documents``           All retrieved chunks (pre-grading).
          - ``filtered_documents``  Chunks that passed relevance grading.
          - ``generation``          Synthesized answer string (markdown).
          - ``retry_count``         Number of fallback invocations (0 on
                                    successful first-pass generation).

    Example::

        import asyncio
        from src.agent import run_agent

        result = asyncio.run(run_agent(
            query="What were the inventory provisions in fiscal 2024?",
            filters={"company_ticker": "NVDA", "fiscal_year": "2024"},
        ))
        print(result["generation"])
    """
    logger.info(
        "run_agent | query=%r | filters=%s | top_k=%d | rerank_top_n=%d",
        query[:80],
        filters,
        top_k,
        rerank_top_n,
    )

    # Inject filters and retrieval hyper-params into the initial state.
    # The ``_filters`` key is a private convention consumed by retrieve_node;
    # it is not part of the public AgentState TypedDict declaration.
    initial_state: Dict[str, Any] = {
        "question": query,
        "documents": [],
        "filtered_documents": [],
        "generation": "",
        "retry_count": 0,
        "_filters": filters,
        "_top_k": top_k,
        "_rerank_top_n": rerank_top_n,
    }

    graph = _get_graph()
    final_state: Dict[str, Any] = await graph.ainvoke(initial_state)

    logger.info(
        "run_agent complete | docs_retrieved=%d | docs_filtered=%d | "
        "generation_len=%d | retry_count=%d",
        len(final_state.get("documents", [])),
        len(final_state.get("filtered_documents", [])),
        len(final_state.get("generation", "")),
        final_state.get("retry_count", 0),
    )
    return final_state
