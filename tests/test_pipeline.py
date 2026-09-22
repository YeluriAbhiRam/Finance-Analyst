"""
tests/test_pipeline.py
======================
Unit tests for the end-to-end RAG pipeline wiring (mocked retrieve + generate).
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional
from unittest.mock import AsyncMock, MagicMock

import pytest

from src.generation import GenerationResult, SourceCitation
from src.pipeline import RAGPipeline, ask
from src.retrieval import RetrievedChunk


@pytest.fixture
def sample_chunks() -> List[RetrievedChunk]:
    return [
        RetrievedChunk(
            chunk_id="c1",
            text="Boeing total revenues were $77,794 million in 2023.",
            metadata={
                "company_ticker": "BA",
                "fiscal_year": "2023",
                "filing_source": "ba-2023.htm",
                "section_name": "Item 8",
            },
            rerank_score=0.9,
            dense_score=0.8,
            rrf_score=0.02,
        ),
        RetrievedChunk(
            chunk_id="c2",
            text="Net loss attributable to Boeing shareholders was $2,222 million.",
            metadata={
                "company_ticker": "BA",
                "fiscal_year": "2023",
                "filing_source": "ba-2023.htm",
                "section_name": "Item 8",
            },
            rerank_score=0.85,
        ),
    ]


@pytest.mark.asyncio
async def test_aask_wires_retrieve_then_generate(
    sample_chunks: List[RetrievedChunk],
) -> None:
    retriever = MagicMock()
    retriever.retrieve = AsyncMock(return_value=sample_chunks)

    generation = GenerationResult(
        question="q",
        answer="Revenue was $77,794 million [Source 1].",
        citations=[
            SourceCitation(
                source_id=1,
                chunk_id="c1",
                filing_source="ba-2023.htm",
                fiscal_year="2023",
                section_name="Item 8",
                company_ticker="BA",
            )
        ],
        evidence_sufficient=True,
        provider="mistral",
        model="ministral-14b-latest",
        evidence_count=2,
    )
    generator = MagicMock()
    generator.agenerate = AsyncMock(return_value=generation)

    pipeline = RAGPipeline(
        retriever=retriever,
        generator=generator,
        top_k=15,
        rerank_top_n=5,
    )
    result = await pipeline.aask(
        "What was Boeing revenue in 2023?",
        filters={"company_ticker": "BA"},
    )

    retriever.retrieve.assert_awaited_once_with(
        query="What was Boeing revenue in 2023?",
        top_k=15,
        rerank_top_n=5,
        filters={"company_ticker": "BA"},
    )
    # Generator must receive the same reranked chunk objects (no re-retrieval).
    generator.agenerate.assert_awaited_once()
    gen_args = generator.agenerate.await_args
    assert gen_args.args[0] == "What was Boeing revenue in 2023?"
    assert gen_args.args[1] is sample_chunks

    assert result.question.startswith("What was Boeing")
    assert "77,794" in result.answer
    assert len(result.sources) == 1
    assert result.sources[0].filing_source == "ba-2023.htm"
    assert len(result.retrieved_chunks) == 2
    assert result.retrieved_chunks[0]["metadata"]["filing_source"] == "ba-2023.htm"
    assert result.metadata.retrieved_count == 2
    assert result.metadata.cited_count == 1
    assert result.metadata.evidence_sufficient is True
    assert result.metadata.retrieval_latency_seconds >= 0
    assert result.metadata.generation_latency_seconds >= 0
    assert result.metadata.total_latency_seconds >= 0
    payload = result.to_dict()
    assert set(payload) >= {
        "question",
        "answer",
        "sources",
        "retrieved_chunks",
        "metadata",
    }


@pytest.mark.asyncio
async def test_aask_empty_question_raises() -> None:
    pipeline = RAGPipeline(
        retriever=MagicMock(),
        generator=MagicMock(),
    )
    with pytest.raises(ValueError):
        await pipeline.aask("   ")
