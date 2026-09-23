"""
src/ui_format.py
================
Markdown rendering helpers for the demo UI.

Kept separate from ``app.py`` so formatters can be unit-tested without
importing the Gradio / Chainlit runtime.
"""

from __future__ import annotations

from typing import List

from src.generation import SourceCitation
from src.pipeline import PipelineResult


def format_source_line(citation: SourceCitation) -> str:
    """
    Build one source bullet from filing provenance only.

    Never invents page numbers — only includes fields present on the citation.
    Omits internal chunk ids from the user-facing view.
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

    label = " — ".join(parts) if parts else "SEC filing excerpt"
    return f"• [Source {citation.source_id}] {label}"


def format_pipeline_response(result: PipelineResult) -> str:
    """Render a ``PipelineResult`` as user-facing markdown (answer + sources)."""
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

    return "\n\n".join(sections)
