"""
src/ui_format.py
================
Markdown rendering helpers for the Chainlit (and future) UI.

Kept separate from ``app.py`` so formatters can be unit-tested without
importing the Chainlit runtime.
"""

from __future__ import annotations

from typing import List

from src.generation import SourceCitation
from src.pipeline import PipelineResult


def format_source_line(citation: SourceCitation) -> str:
    """
    Build one source bullet from pipeline metadata only.

    Never invents page numbers — only includes fields present on the citation.
    """
    parts: List[str] = []

    year = citation.fiscal_year
    doc = citation.document_type or "10-K"
    if year:
        parts.append(f"FY{year} {doc}")
    elif doc:
        parts.append(doc)

    ticker = citation.company_ticker
    filing = citation.filing_source
    if ticker and filing:
        parts.append(f"{ticker} ({filing})")
    elif ticker:
        parts.append(ticker)
    elif filing:
        parts.append(filing)

    if citation.section_name:
        parts.append(citation.section_name)

    label = " — ".join(parts) if parts else f"chunk `{citation.chunk_id}`"
    return f"• [Source {citation.source_id}] {label}"


def format_pipeline_response(result: PipelineResult) -> str:
    """Render a ``PipelineResult`` as professional markdown for the chat UI."""
    meta = result.metadata
    sections: List[str] = []

    if not meta.evidence_sufficient:
        reason = (meta.insufficient_reason or "").strip()
        notice = (
            "**Insufficient evidence**\n\n"
            "The available filings do not contain enough evidence to answer "
            "this question reliably."
        )
        if reason:
            notice += f"\n\n_{reason}_"
        sections.append(notice)

    sections.append(
        "### Answer\n\n" + (result.answer.strip() or "_(No answer produced.)_")
    )

    source_lines = [format_source_line(c) for c in result.sources]
    if source_lines:
        sections.append("### Sources\n\n" + "\n".join(source_lines))
    else:
        sections.append("### Sources\n\n_No sources cited._")

    tech = (
        "<details>\n"
        "<summary>Technical details</summary>\n\n"
        f"- Retrieval latency: **{meta.retrieval_latency_seconds:.2f}s**\n"
        f"- Generation latency: **{meta.generation_latency_seconds:.2f}s**\n"
        f"- Total latency: **{meta.total_latency_seconds:.2f}s**\n"
        f"- Retrieved chunks: **{meta.retrieved_count}**\n"
        f"- Cited sources: **{meta.cited_count}**\n"
        f"- Model: `{meta.provider}/{meta.model}`\n"
        "\n</details>"
    )
    sections.append(tech)
    return "\n\n".join(sections)
