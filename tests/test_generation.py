"""
tests/test_generation.py
========================
Unit tests for grounded answer generation (no live LLM / network required).
"""

from __future__ import annotations

from typing import Any, Dict, List
from unittest.mock import AsyncMock, MagicMock

import pytest

from src.generation import (
    AnswerGenerator,
    GenerationResult,
    SourceCitation,
    _LLMGenerationPayload,
    _citations_from_payload,
    _normalize_answer_text,
    format_evidence_block,
    generate_answer,
)
from src.retrieval import RetrievedChunk


@pytest.fixture
def sample_chunks() -> List[RetrievedChunk]:
    return [
        RetrievedChunk(
            chunk_id="chunk-a",
            text=(
                "Boeing's total revenues were $77,794 million in 2023. "
                "GAAP net loss attributable to Boeing shareholders was $2,222 million."
            ),
            metadata={
                "company_ticker": "BA",
                "fiscal_year": "2023",
                "filing_source": "ba-2023.htm",
                "section_name": "Item 8",
                "document_type": "10-K",
            },
            rerank_score=0.91,
        ),
        RetrievedChunk(
            chunk_id="chunk-b",
            text="Unrelated liquidity discussion for fiscal 2024.",
            metadata={
                "company_ticker": "BA",
                "fiscal_year": "2024",
                "filing_source": "ba-2024.htm",
                "section_name": "Item 7",
                "document_type": "10-K",
            },
            rerank_score=0.40,
        ),
    ]


def test_format_evidence_block_uses_existing_metadata(sample_chunks: List[RetrievedChunk]) -> None:
    block, normalized = format_evidence_block(sample_chunks)
    assert "[Source 1]" in block
    assert "chunk_id=chunk-a" in block
    assert "filing=ba-2023.htm" in block
    assert "fiscal_year=2023" in block
    assert "page=" not in block.lower()  # never invent page numbers
    assert len(normalized) == 2
    assert normalized[0]["chunk_id"] == "chunk-a"


def test_format_evidence_block_accepts_agent_dicts(sample_chunks: List[RetrievedChunk]) -> None:
    as_dicts: List[Dict[str, Any]] = [
        {
            "chunk_id": c.chunk_id,
            "text": c.text,
            "metadata": c.metadata,
            "rerank_score": c.rerank_score,
        }
        for c in sample_chunks
    ]
    block, normalized = format_evidence_block(as_dicts)
    assert "ba-2023.htm" in block
    assert len(normalized) == 2


def test_citations_drop_out_of_range_and_invented_ids(
    sample_chunks: List[RetrievedChunk],
) -> None:
    _, normalized = format_evidence_block(sample_chunks)
    payload = _LLMGenerationPayload(
        answer="Revenue was $77,794 million [Source 1] and also [Source 99].",
        cited_source_ids=[1, 99, 1],
        evidence_sufficient=True,
    )
    citations = _citations_from_payload(payload, normalized)
    assert [c.source_id for c in citations] == [1]
    assert citations[0].filing_source == "ba-2023.htm"
    assert citations[0].fiscal_year == "2023"
    assert citations[0].chunk_id == "chunk-a"


def test_normalize_answer_text_flattens_json_key_factors() -> None:
    raw = (
        '{"evidence_sufficient": true, "answer": {"key_factors": ['
        '{"factor": "Surging demand for AI and data center solutions.", '
        '"supporting_evidence": ["Data Center revenue growth"], '
        '"citations": ["[Source 3] (fiscal_year=2026, section=Item 7 - MD&A)"]'
        "}]}}"
    )
    answer = _normalize_answer_text(raw)
    assert "Surging demand for AI and data center solutions." in answer
    assert "[Source 3]" in answer
    assert "{" not in answer


def test_normalize_answer_text_preserves_plain_prose() -> None:
    answer = _normalize_answer_text(
        "Revenue was $77,794 million [Source 1]."
    )
    assert answer == "Revenue was $77,794 million [Source 1]."


@pytest.mark.asyncio
async def test_agenerate_normalizes_json_answer_from_structured_llm(
    sample_chunks: List[RetrievedChunk],
) -> None:
    payload = _LLMGenerationPayload(
        answer=(
            '{"evidence_sufficient": true, "answer": {"key_factors": ['
            '{"factor": "AI demand drove Data Center growth.", '
            '"citations": ["[Source 1]"]}]}}'
        ),
        cited_source_ids=[1],
        evidence_sufficient=True,
    )
    structured = MagicMock()
    structured.ainvoke = AsyncMock(return_value=payload)
    mock_llm = MagicMock()
    mock_llm.with_structured_output.return_value = structured

    result = await AnswerGenerator(llm=mock_llm).agenerate(
        "Why did NVIDIA stock rise?",
        sample_chunks,
    )
    assert "AI demand drove Data Center growth." in result.answer
    assert "{" not in result.answer


def test_citations_harvest_from_answer_when_ids_missing(
    sample_chunks: List[RetrievedChunk],
) -> None:
    _, normalized = format_evidence_block(sample_chunks)
    payload = _LLMGenerationPayload(
        answer="See [Source 2] for liquidity.",
        cited_source_ids=[],
        evidence_sufficient=True,
    )
    citations = _citations_from_payload(payload, normalized)
    assert [c.source_id for c in citations] == [2]
    assert citations[0].filing_source == "ba-2024.htm"


def test_generation_result_to_markdown() -> None:
    result = GenerationResult(
        question="q",
        answer="Boeing revenue was $77,794 million [Source 1].",
        citations=[
            SourceCitation(
                source_id=1,
                chunk_id="chunk-a",
                filing_source="ba-2023.htm",
                fiscal_year="2023",
                section_name="Item 8",
                company_ticker="BA",
            )
        ],
        evidence_sufficient=True,
        provider="mistral",
        model="ministral-14b-latest",
        evidence_count=1,
    )
    md = result.to_markdown()
    assert "### Sources" in md
    assert "ba-2023.htm" in md
    assert "chunk_id=chunk-a" in md


@pytest.mark.asyncio
async def test_agenerate_empty_evidence_no_llm_call() -> None:
    mock_llm = MagicMock()
    generator = AnswerGenerator(llm=mock_llm)
    result = await generator.agenerate("What was revenue?", [])
    assert result.evidence_sufficient is False
    assert "do not contain enough evidence" in result.answer.lower()
    mock_llm.with_structured_output.assert_not_called()


@pytest.mark.asyncio
async def test_agenerate_with_mocked_structured_llm(
    sample_chunks: List[RetrievedChunk],
) -> None:
    payload = _LLMGenerationPayload(
        answer=(
            "In fiscal 2023, Boeing reported total revenues of $77,794 million "
            "and a GAAP net loss attributable to shareholders of $2,222 million [Source 1]."
        ),
        cited_source_ids=[1],
        evidence_sufficient=True,
    )
    structured = MagicMock()
    structured.ainvoke = AsyncMock(return_value=payload)
    mock_llm = MagicMock()
    mock_llm.with_structured_output.return_value = structured

    generator = AnswerGenerator(llm=mock_llm)
    result = await generator.agenerate(
        "What was Boeing's 2023 revenue and net loss?",
        sample_chunks,
    )

    assert result.evidence_sufficient is True
    assert "77,794" in result.answer
    assert len(result.citations) == 1
    assert result.citations[0].filing_source == "ba-2023.htm"
    assert "### Sources" in result.to_markdown()
    mock_llm.with_structured_output.assert_called_once()


@pytest.mark.asyncio
async def test_agenerate_insufficient_evidence_flag(
    sample_chunks: List[RetrievedChunk],
) -> None:
    payload = _LLMGenerationPayload(
        answer="The available documents do not contain enough evidence about CapEx in 2010.",
        cited_source_ids=[],
        evidence_sufficient=False,
        insufficient_reason="No CapEx figures for 2010 in the supplied passages.",
    )
    structured = MagicMock()
    structured.ainvoke = AsyncMock(return_value=payload)
    mock_llm = MagicMock()
    mock_llm.with_structured_output.return_value = structured

    result = await generate_answer(
        "What was CapEx in 2010?",
        sample_chunks,
        generator=AnswerGenerator(llm=mock_llm),
    )
    assert result.evidence_sufficient is False
    assert result.insufficient_reason is not None
    assert result.citations == []
