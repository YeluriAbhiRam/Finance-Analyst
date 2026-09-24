"""
src/generation.py
=================
Grounded answer generation over retrieved SEC 10-K evidence.

Pipeline position:
  User Query → HybridRetriever → reranked chunks → AnswerGenerator → structured answer

This module does not perform retrieval. It accepts ``RetrievedChunk`` instances
(or equivalent dicts already used by the agent) and synthesizes an answer with
the configured chat LLM (default: Mistral ``ministral-14b-latest``).
"""

from __future__ import annotations

import json
import logging
import os
import re
from typing import Any, Dict, List, Optional, Sequence, Union

from dotenv import load_dotenv
from pydantic import BaseModel, Field

from src.llm import build_chat_llm, resolve_llm_model, resolve_llm_provider
from src.retrieval import RetrievedChunk

load_dotenv()

logger = logging.getLogger("rag.generation")

# ─── Configuration (env / settings) ───────────────────────────────────────────

try:
    from config.settings import (
        GENERATION_MAX_EVIDENCE_CHARS,
        GENERATION_TEMPERATURE,
    )
except ImportError:
    GENERATION_TEMPERATURE = float(os.getenv("GENERATION_TEMPERATURE", "0.0"))
    GENERATION_MAX_EVIDENCE_CHARS = int(
        os.getenv("GENERATION_MAX_EVIDENCE_CHARS", "4000")
    )

EvidenceInput = Union[RetrievedChunk, Dict[str, Any]]


# ─────────────────────────────────────────────────────────────────────────────
# Structured response models (UI-consumable)
# ─────────────────────────────────────────────────────────────────────────────


class SourceCitation(BaseModel):
    """One evidence reference grounded in a retrieved chunk's real metadata."""

    source_id: int = Field(..., description="1-based [Source N] label used in the answer")
    chunk_id: str
    filing_source: Optional[str] = None
    company_ticker: Optional[str] = None
    fiscal_year: Optional[str] = None
    section_name: Optional[str] = None
    document_type: Optional[str] = None
    rerank_score: Optional[float] = None
    excerpt: Optional[str] = Field(
        default=None,
        description="Short excerpt from the chunk text for UI display",
    )


class GenerationResult(BaseModel):
    """Structured generation output for UI / API consumers."""

    question: str
    answer: str
    citations: List[SourceCitation] = Field(default_factory=list)
    evidence_sufficient: bool = True
    insufficient_reason: Optional[str] = None
    provider: str = ""
    model: str = ""
    evidence_count: int = 0

    def to_markdown(self) -> str:
        """
        Markdown form compatible with the existing golden-eval ``generation``
        field (answer body + optional Sources block).
        """
        if not self.evidence_sufficient and not self.citations:
            return self.answer

        lines = [self.answer.strip(), "", "### Sources"]
        if not self.citations:
            lines.append("_No sources cited._")
            return "\n".join(lines)

        for cite in self.citations:
            parts = [
                f"[Source {cite.source_id}]",
                f"chunk_id={cite.chunk_id}",
            ]
            if cite.filing_source:
                parts.append(f"filing={cite.filing_source}")
            if cite.fiscal_year:
                parts.append(f"fiscal_year={cite.fiscal_year}")
            if cite.section_name:
                parts.append(f"section={cite.section_name}")
            if cite.company_ticker:
                parts.append(f"ticker={cite.company_ticker}")
            lines.append("- " + " | ".join(parts))
        return "\n".join(lines)

    def to_dict(self) -> Dict[str, Any]:
        """Plain dict for JSON / Chainlit consumers."""
        return self.model_dump()


class _LLMGenerationPayload(BaseModel):
    """Structured schema requested from the chat LLM."""

    answer: str = Field(
        ...,
        description=(
            "Grounded natural-language answer. Use [Source N] inline citations. "
            "If evidence is insufficient, set evidence_sufficient=false, explain what "
            "is missing, and do not invent figures or citations."
        ),
    )
    cited_source_ids: List[int] = Field(
        default_factory=list,
        description="1-based Source N ids actually used in the answer",
    )
    evidence_sufficient: bool = Field(
        default=True,
        description=(
            "False when the supplied passages cannot support a complete answer. "
            "Defaults to True if omitted by the model."
        ),
    )
    insufficient_reason: Optional[str] = Field(
        default=None,
        description="Brief reason when evidence_sufficient is False",
    )


# ─────────────────────────────────────────────────────────────────────────────
# Context assembly
# ─────────────────────────────────────────────────────────────────────────────


def _as_chunk_dict(item: EvidenceInput) -> Dict[str, Any]:
    """Normalize ``RetrievedChunk`` or agent dict into a common shape."""
    if isinstance(item, RetrievedChunk):
        return {
            "chunk_id": item.chunk_id,
            "text": item.text,
            "metadata": dict(item.metadata or {}),
            "rerank_score": item.rerank_score,
            "rrf_score": item.rrf_score,
            "dense_score": item.dense_score,
            "sparse_score": item.sparse_score,
        }
    if not isinstance(item, dict):
        raise TypeError(
            f"Evidence item must be RetrievedChunk or dict, got {type(item)!r}"
        )
    meta = item.get("metadata") or {}
    return {
        "chunk_id": str(item.get("chunk_id", "")),
        "text": str(item.get("text", "")),
        "metadata": dict(meta),
        "rerank_score": item.get("rerank_score"),
        "rrf_score": item.get("rrf_score"),
        "dense_score": item.get("dense_score"),
        "sparse_score": item.get("sparse_score"),
    }


def _meta_str(meta: Dict[str, Any], key: str) -> Optional[str]:
    value = meta.get(key)
    if value is None or value == "":
        return None
    return str(value)


def format_evidence_block(
    evidence: Sequence[EvidenceInput],
    *,
    max_chars_per_chunk: int = GENERATION_MAX_EVIDENCE_CHARS,
) -> tuple[str, List[Dict[str, Any]]]:
    """
    Build the numbered context block and a parallel list of normalized chunks.

    Uses only metadata fields already present on chunks (filing_source,
    fiscal_year, section_name, company_ticker, …). Does not invent page numbers.
    """
    normalized: List[Dict[str, Any]] = []
    parts: List[str] = []

    for index, item in enumerate(evidence, start=1):
        chunk = _as_chunk_dict(item)
        meta = chunk["metadata"]
        text = (chunk["text"] or "")[:max_chars_per_chunk]
        label_bits = [
            f"[Source {index}]",
            f"chunk_id={chunk['chunk_id'] or 'unknown'}",
        ]
        for key, label in (
            ("filing_source", "filing"),
            ("company_ticker", "ticker"),
            ("fiscal_year", "fiscal_year"),
            ("section_name", "section"),
            ("document_type", "document_type"),
        ):
            value = _meta_str(meta, key)
            if value:
                label_bits.append(f"{label}={value}")
        if chunk.get("rerank_score") is not None:
            label_bits.append(f"rerank_score={float(chunk['rerank_score']):.4f}")

        parts.append(f"{' | '.join(label_bits)}\n{text}")
        normalized.append(chunk)

    return "\n\n---\n\n".join(parts), normalized


SYSTEM_PROMPT = """You are a senior financial analyst assistant specialising in SEC 10-K filings.

Answer the user's question using ONLY the provided source passages.
Rules you must follow:
1. Do not use outside knowledge. If the passages are insufficient, set evidence_sufficient=false, explain what is missing, and do not invent figures or citations.
2. Cite evidence inline with [Source N] labels that match the supplied passages. Only cite sources that support claims you make.
3. Preserve exact numbers as written in the evidence. Do not invent rounding or units.
4. Avoid unsupported calculations. If you derive a figure (e.g. YoY change) from reported values, explicitly label it as a calculation and show the inputs. Prefer reporting values as stated in the filing.
5. When discussing numbers from different filings or years, always name the fiscal year and document (filing / ticker) so periods are not mixed.
6. Never invent page numbers, filing names, chunk ids, or source labels that were not provided.
7. Be precise and concise.
8. The answer field must be plain natural-language prose with inline [Source N] citations. Never return JSON, YAML, code blocks, or nested objects in the answer."""


def build_generation_messages(question: str, context_block: str) -> List[Dict[str, str]]:
    """Return chat messages for the generation call (also useful for tests)."""
    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {
            "role": "user",
            "content": (
                f"Question:\n{question}\n\n"
                f"Context passages:\n{context_block}\n\n"
                "Respond using the structured schema."
            ),
        },
    ]


_SOURCE_REF_RE = re.compile(r"\[Source\s+(\d+)\]", re.IGNORECASE)


def _stringify_answer_value(value: Any) -> str:
    """Render nested model output as readable prose."""
    if isinstance(value, dict):
        return _format_structured_answer_dict(value)
    if isinstance(value, list):
        parts = [_stringify_answer_value(item) for item in value]
        return "; ".join(part for part in parts if part)
    return str(value).strip()


def _format_structured_answer_dict(data: Dict[str, Any]) -> str:
    """
    Convert accidental JSON-shaped answers into markdown prose for the UI.

    Some providers occasionally nest objects (e.g. ``key_factors``) inside the
    ``answer`` field despite the structured schema requesting a string.
    """
    wrapper_keys = {
        "evidence_sufficient",
        "answer",
        "cited_source_ids",
        "insufficient_reason",
    }
    if set(data.keys()) <= wrapper_keys and isinstance(data.get("answer"), (dict, list)):
        return _stringify_answer_value(data["answer"])

    key_factors = data.get("key_factors")
    if isinstance(key_factors, list):
        lines: List[str] = []
        for index, item in enumerate(key_factors, start=1):
            if not isinstance(item, dict):
                lines.append(f"{index}. {item}")
                continue
            factor = (
                item.get("factor")
                or item.get("title")
                or item.get("summary")
                or "Factor"
            )
            lines.append(f"{index}. **{str(factor).strip()}**")
            evidence = item.get("supporting_evidence")
            if isinstance(evidence, list):
                for entry in evidence:
                    if isinstance(entry, dict):
                        detail = (
                            entry.get("description")
                            or entry.get("text")
                            or entry.get("summary")
                        )
                        if detail:
                            lines.append(f"   - {detail}")
                    elif entry:
                        lines.append(f"   - {entry}")
            elif evidence:
                lines.append(f"   - {evidence}")
            citations = item.get("citations")
            if citations:
                if isinstance(citations, list):
                    cite_text = " ".join(str(cite) for cite in citations)
                else:
                    cite_text = str(citations)
                if cite_text:
                    lines.append(f"   - {cite_text}")
        return "\n".join(lines)

    for key in ("summary", "text", "content", "response"):
        value = data.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()

    lines: List[str] = []
    for key, value in data.items():
        if key in wrapper_keys:
            continue
        label = key.replace("_", " ").strip().title()
        if isinstance(value, (dict, list)):
            rendered = _stringify_answer_value(value)
            if rendered:
                lines.append(f"- **{label}:** {rendered}")
        elif value:
            lines.append(f"- **{label}:** {value}")
    if lines:
        return "\n".join(lines)
    return json.dumps(data, indent=2)


def _normalize_answer_text(answer: Any) -> str:
    """Ensure UI consumers always receive markdown prose, not raw JSON."""
    if answer is None:
        return ""
    if isinstance(answer, dict):
        return _format_structured_answer_dict(answer).strip()
    text = str(answer).strip()
    if not text:
        return ""
    if text.startswith("{") or text.startswith("["):
        try:
            parsed = json.loads(text)
        except json.JSONDecodeError:
            return text
        if isinstance(parsed, dict):
            return _format_structured_answer_dict(parsed).strip()
        if isinstance(parsed, list):
            return _stringify_answer_value(parsed).strip()
    return text


def _citations_from_payload(
    payload: _LLMGenerationPayload,
    normalized: List[Dict[str, Any]],
    *,
    excerpt_chars: int = 240,
) -> List[SourceCitation]:
    """Map LLM-cited source ids onto real chunk metadata; drop invent/out-of-range ids."""
    valid_ids = set(range(1, len(normalized) + 1))
    requested = list(payload.cited_source_ids)

    # Fallback: harvest [Source N] markers from the answer body if the model
    # forgot to populate cited_source_ids.
    if not requested:
        requested = [int(m) for m in _SOURCE_REF_RE.findall(payload.answer)]

    seen: set[int] = set()
    citations: List[SourceCitation] = []
    for source_id in requested:
        if source_id not in valid_ids or source_id in seen:
            continue
        seen.add(source_id)
        chunk = normalized[source_id - 1]
        meta = chunk.get("metadata") or {}
        text = chunk.get("text") or ""
        citations.append(
            SourceCitation(
                source_id=source_id,
                chunk_id=str(chunk.get("chunk_id") or ""),
                filing_source=_meta_str(meta, "filing_source"),
                company_ticker=_meta_str(meta, "company_ticker"),
                fiscal_year=_meta_str(meta, "fiscal_year"),
                section_name=_meta_str(meta, "section_name"),
                document_type=_meta_str(meta, "document_type"),
                rerank_score=(
                    float(chunk["rerank_score"])
                    if chunk.get("rerank_score") is not None
                    else None
                ),
                excerpt=(text[:excerpt_chars] + ("…" if len(text) > excerpt_chars else ""))
                or None,
            )
        )
    return citations


def _insufficient_result(
    question: str,
    reason: str,
    *,
    provider: str,
    model: str,
    evidence_count: int = 0,
) -> GenerationResult:
    answer = (
        "The available documents do not contain enough evidence to answer "
        f"this question reliably. {reason}"
    ).strip()
    return GenerationResult(
        question=question,
        answer=answer,
        citations=[],
        evidence_sufficient=False,
        insufficient_reason=reason,
        provider=provider,
        model=model,
        evidence_count=evidence_count,
    )


# ─────────────────────────────────────────────────────────────────────────────
# Generator
# ─────────────────────────────────────────────────────────────────────────────


class AnswerGenerator:
    """
    Grounded generation over retrieved / reranked chunks.

    Usage::

        generator = AnswerGenerator()
        result = await generator.agenerate(question, retrieved_chunks)
        print(result.answer)
        print(result.to_markdown())  # eval / markdown consumers
    """

    def __init__(
        self,
        *,
        temperature: Optional[float] = None,
        max_chars_per_chunk: Optional[int] = None,
        llm: Any = None,
    ) -> None:
        self._temperature = (
            GENERATION_TEMPERATURE if temperature is None else float(temperature)
        )
        self._max_chars = (
            GENERATION_MAX_EVIDENCE_CHARS
            if max_chars_per_chunk is None
            else int(max_chars_per_chunk)
        )
        self._llm = llm
        self._provider = resolve_llm_provider()
        self._model = resolve_llm_model(self._provider)

    def _get_llm(self) -> Any:
        if self._llm is None:
            self._llm = build_chat_llm(temperature=self._temperature)
            self._provider = resolve_llm_provider()
            self._model = resolve_llm_model(self._provider)
        return self._llm

    async def agenerate(
        self,
        question: str,
        evidence: Sequence[EvidenceInput],
    ) -> GenerationResult:
        """
        Async generation entry point.

        Args:
            question: User question.
            evidence: Reranked ``RetrievedChunk`` list (or agent document dicts).

        Returns:
            ``GenerationResult`` with answer, citations, and sufficiency flag.
        """
        question = (question or "").strip()
        if not question:
            raise ValueError("question must be a non-empty string")

        provider = self._provider
        model = self._model

        if not evidence:
            return _insufficient_result(
                question,
                "No retrieved passages were supplied.",
                provider=provider,
                model=model,
                evidence_count=0,
            )

        context_block, normalized = format_evidence_block(
            evidence,
            max_chars_per_chunk=self._max_chars,
        )
        if not any((c.get("text") or "").strip() for c in normalized):
            return _insufficient_result(
                question,
                "Retrieved passages contained no usable text.",
                provider=provider,
                model=model,
                evidence_count=len(normalized),
            )

        messages = build_generation_messages(question, context_block)
        llm = self._get_llm()
        provider = resolve_llm_provider()
        model = resolve_llm_model(provider)

        try:
            structured_llm = llm.with_structured_output(_LLMGenerationPayload)
            payload = await structured_llm.ainvoke(
                [
                    ("system", messages[0]["content"]),
                    ("human", messages[1]["content"]),
                ]
            )
            if not isinstance(payload, _LLMGenerationPayload):
                # Some providers return a dict-like object.
                payload = _LLMGenerationPayload.model_validate(payload)
        except Exception as exc:
            logger.exception("Structured generation failed; attempting free-text fallback")
            try:
                payload = await self._agenerate_freetext_fallback(
                    llm, messages, normalized
                )
            except Exception as fallback_exc:
                logger.exception("Generation fallback also failed")
                raise RuntimeError(
                    f"Answer generation failed: {type(exc).__name__}: {exc}; "
                    f"fallback: {type(fallback_exc).__name__}: {fallback_exc}"
                ) from fallback_exc

        citations = _citations_from_payload(payload, normalized)
        evidence_sufficient = bool(payload.evidence_sufficient)
        answer = _normalize_answer_text(payload.answer)
        if not evidence_sufficient and not answer:
            return _insufficient_result(
                question,
                payload.insufficient_reason
                or "The model reported insufficient evidence.",
                provider=provider,
                model=model,
                evidence_count=len(normalized),
            )

        return GenerationResult(
            question=question,
            answer=answer,
            citations=citations,
            evidence_sufficient=evidence_sufficient,
            insufficient_reason=payload.insufficient_reason,
            provider=provider,
            model=model,
            evidence_count=len(normalized),
        )

    async def _agenerate_freetext_fallback(
        self,
        llm: Any,
        messages: List[Dict[str, str]],
        normalized: List[Dict[str, Any]],
    ) -> _LLMGenerationPayload:
        """Fallback when structured output is unavailable for the provider."""
        from langchain_core.output_parsers import StrOutputParser
        from langchain_core.prompts import ChatPromptTemplate

        prompt = ChatPromptTemplate.from_messages(
            [
                ("system", "{system}"),
                ("human", "{human}"),
            ]
        )
        chain = prompt | llm | StrOutputParser()
        text: str = await chain.ainvoke(
            {"system": messages[0]["content"], "human": messages[1]["content"]}
        )
        cited = [int(m) for m in _SOURCE_REF_RE.findall(text)]
        # Heuristic: treat explicit insufficiency phrasing as insufficient.
        lowered = text.lower()
        insufficient = any(
            phrase in lowered
            for phrase in (
                "do not contain enough evidence",
                "does not contain enough evidence",
                "insufficient evidence",
                "not enough information",
                "cannot answer from the provided",
            )
        )
        return _LLMGenerationPayload(
            answer=text.strip(),
            cited_source_ids=cited,
            evidence_sufficient=not insufficient,
            insufficient_reason=(
                "Model indicated insufficient evidence in free-text response"
                if insufficient
                else None
            ),
        )

    def generate(
        self,
        question: str,
        evidence: Sequence[EvidenceInput],
    ) -> GenerationResult:
        """Synchronous wrapper around ``agenerate`` for scripts / notebooks."""
        import asyncio

        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            loop = None

        if loop and loop.is_running():
            raise RuntimeError(
                "generate() cannot be called from a running event loop; "
                "use await agenerate(...) instead."
            )
        return asyncio.run(self.agenerate(question, evidence))


async def generate_answer(
    question: str,
    evidence: Sequence[EvidenceInput],
    *,
    generator: Optional[AnswerGenerator] = None,
) -> GenerationResult:
    """Convenience async helper used by the agent and smoke tests."""
    gen = generator or AnswerGenerator()
    return await gen.agenerate(question, evidence)
