"""
src/pipeline.py
===============
End-to-end Financial RAG pipeline (no agentic orchestration).

  question → HybridRetriever (dense + rerank) → AnswerGenerator → structured result

Reuses existing retrieval/reranking and generation modules. Does not create a
second vector store, embedding path, or LangGraph workflow.
"""

from __future__ import annotations

import logging
import os
import time
from typing import Any, Dict, List, Optional

from dotenv import load_dotenv
from pydantic import BaseModel, Field

from src.generation import AnswerGenerator, GenerationResult, SourceCitation
from src.retrieval import HybridRetriever, RetrievedChunk

load_dotenv()

logger = logging.getLogger("rag.pipeline")

_DEFAULT_TOP_K = int(os.getenv("PIPELINE_TOP_K", "20"))
_DEFAULT_RERANK_TOP_N = int(os.getenv("PIPELINE_RERANK_TOP_N", "10"))


class PipelineMetadata(BaseModel):
    """Timing and run configuration for a single pipeline invocation."""

    retrieval_latency_seconds: float
    generation_latency_seconds: float
    total_latency_seconds: float
    evidence_sufficient: bool
    insufficient_reason: Optional[str] = None
    provider: str = ""
    model: str = ""
    top_k: int = _DEFAULT_TOP_K
    rerank_top_n: int = _DEFAULT_RERANK_TOP_N
    filters: Optional[Dict[str, Any]] = None
    retrieved_count: int = 0
    cited_count: int = 0


class PipelineResult(BaseModel):
    """
    Structured end-to-end RAG response for programmatic / future UI consumers.

    Shape matches the requested contract:
      question, answer, sources, retrieved_chunks, metadata (latencies + extras)
    """

    question: str
    answer: str
    sources: List[SourceCitation] = Field(default_factory=list)
    retrieved_chunks: List[Dict[str, Any]] = Field(default_factory=list)
    metadata: PipelineMetadata
    answer_markdown: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return self.model_dump()


def _chunk_to_dict(chunk: RetrievedChunk) -> Dict[str, Any]:
    """Serialize a retrieved chunk while preserving provenance metadata."""
    return {
        "chunk_id": chunk.chunk_id,
        "text": chunk.text,
        "metadata": dict(chunk.metadata or {}),
        "dense_score": chunk.dense_score,
        "sparse_score": chunk.sparse_score,
        "rrf_score": chunk.rrf_score,
        "rerank_score": chunk.rerank_score,
    }


class RAGPipeline:
    """
    Thin orchestrator: retrieve → (already-reranked) evidence → generate.

    Usage::

        pipeline = RAGPipeline()
        result = await pipeline.aask("What was Boeing revenue in 2023?")
        print(result.answer)
        print(result.sources)
        pipeline.close()
    """

    def __init__(
        self,
        *,
        retriever: Optional[HybridRetriever] = None,
        generator: Optional[AnswerGenerator] = None,
        top_k: int = _DEFAULT_TOP_K,
        rerank_top_n: int = _DEFAULT_RERANK_TOP_N,
    ) -> None:
        self._owns_retriever = retriever is None
        self._retriever = retriever
        self._generator = generator or AnswerGenerator()
        self._top_k = top_k
        self._rerank_top_n = rerank_top_n

    def _get_retriever(self) -> HybridRetriever:
        if self._retriever is None:
            logger.info("Initialising HybridRetriever for RAGPipeline …")
            self._retriever = HybridRetriever()
        return self._retriever

    async def aask(
        self,
        question: str,
        *,
        filters: Optional[Dict[str, Any]] = None,
        top_k: Optional[int] = None,
        rerank_top_n: Optional[int] = None,
    ) -> PipelineResult:
        """
        Async end-to-end: retrieve + rerank → generate.

        Only the selected/reranked chunks are passed to the generator.
        """
        question = (question or "").strip()
        if not question:
            raise ValueError("question must be a non-empty string")

        top_k = self._top_k if top_k is None else int(top_k)
        rerank_top_n = self._rerank_top_n if rerank_top_n is None else int(rerank_top_n)

        t0 = time.perf_counter()
        retriever = self._get_retriever()
        chunks: List[RetrievedChunk] = await retriever.retrieve(
            query=question,
            top_k=top_k,
            rerank_top_n=rerank_top_n,
            filters=filters,
        )
        t1 = time.perf_counter()
        retrieval_latency = t1 - t0

        generation: GenerationResult = await self._generator.agenerate(
            question, chunks
        )
        t2 = time.perf_counter()
        generation_latency = t2 - t1
        total_latency = t2 - t0

        retrieved_payload = [_chunk_to_dict(c) for c in chunks]
        meta = PipelineMetadata(
            retrieval_latency_seconds=round(retrieval_latency, 4),
            generation_latency_seconds=round(generation_latency, 4),
            total_latency_seconds=round(total_latency, 4),
            evidence_sufficient=generation.evidence_sufficient,
            insufficient_reason=generation.insufficient_reason,
            provider=generation.provider,
            model=generation.model,
            top_k=top_k,
            rerank_top_n=rerank_top_n,
            filters=filters,
            retrieved_count=len(retrieved_payload),
            cited_count=len(generation.citations),
        )

        logger.info(
            "pipeline complete | retrieved=%d | cited=%d | sufficient=%s | "
            "retrieval=%.2fs | generation=%.2fs | total=%.2fs",
            meta.retrieved_count,
            meta.cited_count,
            meta.evidence_sufficient,
            meta.retrieval_latency_seconds,
            meta.generation_latency_seconds,
            meta.total_latency_seconds,
        )

        return PipelineResult(
            question=question,
            answer=generation.answer,
            sources=list(generation.citations),
            retrieved_chunks=retrieved_payload,
            metadata=meta,
            answer_markdown=generation.to_markdown(),
        )

    def ask(
        self,
        question: str,
        *,
        filters: Optional[Dict[str, Any]] = None,
        top_k: Optional[int] = None,
        rerank_top_n: Optional[int] = None,
    ) -> PipelineResult:
        """Synchronous wrapper for scripts / notebooks."""
        import asyncio

        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            loop = None
        if loop and loop.is_running():
            raise RuntimeError(
                "ask() cannot be called from a running event loop; "
                "use await aask(...) instead."
            )
        return asyncio.run(
            self.aask(
                question,
                filters=filters,
                top_k=top_k,
                rerank_top_n=rerank_top_n,
            )
        )

    def close(self) -> None:
        """Release retriever resources when this pipeline owns them."""
        if self._owns_retriever and self._retriever is not None:
            try:
                self._retriever.close()
            except Exception as exc:  # best-effort
                logger.debug("Retriever close skipped: %s", exc)
            self._retriever = None

    def __enter__(self) -> "RAGPipeline":
        return self

    def __exit__(self, *_: Any) -> None:
        self.close()


async def aask(
    question: str,
    *,
    filters: Optional[Dict[str, Any]] = None,
    top_k: int = _DEFAULT_TOP_K,
    rerank_top_n: int = _DEFAULT_RERANK_TOP_N,
    pipeline: Optional[RAGPipeline] = None,
) -> PipelineResult:
    """Convenience async helper that owns a short-lived pipeline if needed."""
    owns = pipeline is None
    pipe = pipeline or RAGPipeline(top_k=top_k, rerank_top_n=rerank_top_n)
    try:
        return await pipe.aask(
            question,
            filters=filters,
            top_k=top_k,
            rerank_top_n=rerank_top_n,
        )
    finally:
        if owns:
            pipe.close()


def ask(
    question: str,
    *,
    filters: Optional[Dict[str, Any]] = None,
    top_k: int = _DEFAULT_TOP_K,
    rerank_top_n: int = _DEFAULT_RERANK_TOP_N,
) -> PipelineResult:
    """Convenience sync helper for one-shot CLI / notebook use."""
    import asyncio

    return asyncio.run(
        aask(
            question,
            filters=filters,
            top_k=top_k,
            rerank_top_n=rerank_top_n,
        )
    )
