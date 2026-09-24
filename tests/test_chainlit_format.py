"""
tests/test_chainlit_format.py
=============================
Unit tests for Chainlit response formatting (no Chainlit server / network).
"""

from __future__ import annotations

from src.generation import SourceCitation
from src.pipeline import PipelineMetadata, PipelineResult
from src.ui_format import format_pipeline_response, format_source_line


def _result(**kwargs) -> PipelineResult:
    meta = PipelineMetadata(
        retrieval_latency_seconds=1.2,
        generation_latency_seconds=2.3,
        total_latency_seconds=3.5,
        evidence_sufficient=kwargs.pop("evidence_sufficient", True),
        insufficient_reason=kwargs.pop("insufficient_reason", None),
        provider="mistral",
        model="ministral-14b-latest",
        retrieved_count=10,
        cited_count=kwargs.pop("cited_count", 1),
    )
    return PipelineResult(
        question="q",
        answer=kwargs.get("answer", "Revenue was $77,794 million [Source 1]."),
        sources=kwargs.get("sources", []),
        retrieved_chunks=[],
        metadata=meta,
        answer_markdown="",
    )


def test_source_line_uses_only_available_metadata() -> None:
    line = format_source_line(
        SourceCitation(
            source_id=1,
            chunk_id="abc",
            filing_source="ba-2023.htm",
            company_ticker="BA",
            fiscal_year="2023",
            section_name="Item 8 - Financial Statements",
            document_type="10-K",
        )
    )
    assert "FY2023 10-K" in line
    assert "BA (ba-2023.htm)" in line
    assert "Item 8" in line
    assert "page" not in line.lower()


def test_source_line_omits_missing_fields_without_inventing_pages() -> None:
    line = format_source_line(
        SourceCitation(source_id=2, chunk_id="xyz", fiscal_year="2024")
    )
    assert "FY2024" in line
    assert "page" not in line.lower()


def test_format_includes_answer_and_sources_only() -> None:
    md = format_pipeline_response(
        _result(
            sources=[
                SourceCitation(
                    source_id=1,
                    chunk_id="c1",
                    filing_source="nvda-2024.htm",
                    company_ticker="NVDA",
                    fiscal_year="2024",
                    section_name="Item 7 - MD&A",
                )
            ]
        )
    )
    assert "### Answer" in md
    assert "### Sources" in md
    assert "nvda-2024.htm" in md
    assert "Technical details" not in md
    assert "ministral" not in md.lower()
    assert "latency" not in md.lower()
    assert "chunk" not in md.lower()


def test_insufficient_evidence_banner() -> None:
    md = format_pipeline_response(
        _result(
            evidence_sufficient=False,
            insufficient_reason="No FY2099 data in corpus.",
            answer="The available documents do not contain enough evidence.",
            sources=[],
            cited_count=0,
        )
    )
    assert "Insufficient evidence" in md
    assert "No FY2099 data in corpus." in md
    assert "_No sources cited._" in md
