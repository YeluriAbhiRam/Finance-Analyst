#!/usr/bin/env python3
"""Run the end-to-end Financial RAG pipeline from the command line.

Usage:
    PYTHONPATH=. .venv/bin/python scripts/ask.py "What was Boeing revenue in 2023?"
    PYTHONPATH=. .venv/bin/python scripts/ask.py --smoke
    PYTHONPATH=. .venv/bin/python scripts/ask.py --json "NVIDIA inventory provisions FY2024"

Environment (optional):
    PIPELINE_TOP_K=20
    PIPELINE_RERANK_TOP_N=10
"""

from __future__ import annotations

import argparse
import asyncio
import json
import logging
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))
load_dotenv(PROJECT_ROOT / ".env")

from src.pipeline import RAGPipeline, PipelineResult  # noqa: E402

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    datefmt="%Y-%m-%dT%H:%M:%S",
)
# Keep HTTP noise down for readable CLI output.
for _noisy in ("httpx", "httpcore", "urllib3"):
    logging.getLogger(_noisy).setLevel(logging.WARNING)

SMOKE_CASES: List[Dict[str, Any]] = [
    {
        "category": "factual_lookup",
        "question": (
            "What business segments does NVIDIA report in its fiscal 2024 Form 10-K?"
        ),
        "filters": {"company_ticker": "NVDA"},
    },
    {
        "category": "numerical",
        "question": (
            "What was Boeing's total consolidated revenue and GAAP net loss "
            "attributable to shareholders in 2023?"
        ),
        "filters": {"company_ticker": "BA"},
    },
    {
        "category": "cross_year_comparison",
        "question": (
            "How did NVIDIA's Data Center revenue change from fiscal 2023 to "
            "fiscal 2024?"
        ),
        "filters": {"company_ticker": "NVDA"},
    },
    {
        "category": "multi_evidence",
        "question": (
            "Compare Boeing's 2023 commercial airplanes revenue with NVIDIA's "
            "fiscal 2024 Data Center revenue."
        ),
        "filters": None,  # multi-company — no single ticker filter
    },
    {
        "category": "unanswerable",
        "question": (
            "What was JPMorgan's total assets as of December 31, 2099?"
        ),
        "filters": {"company_ticker": "JPM"},
    },
]


def _parse_filters(raw: Optional[str]) -> Optional[Dict[str, Any]]:
    if not raw:
        return None
    filters: Dict[str, Any] = {}
    for part in raw.split(","):
        if "=" not in part:
            raise SystemExit(f"Invalid filter '{part}'. Use key=value pairs.")
        key, value = part.split("=", 1)
        filters[key.strip()] = value.strip()
    return filters or None


def _print_human(result: PipelineResult, *, category: Optional[str] = None) -> None:
    meta = result.metadata
    if category:
        print(f"\n{'=' * 80}\nCATEGORY: {category}")
    print(f"QUESTION: {result.question}")
    print(
        f"LATENCY: retrieval={meta.retrieval_latency_seconds:.2f}s | "
        f"generation={meta.generation_latency_seconds:.2f}s | "
        f"total={meta.total_latency_seconds:.2f}s"
    )
    print(
        f"STATUS: sufficient={meta.evidence_sufficient} | "
        f"retrieved={meta.retrieved_count} | cited={meta.cited_count} | "
        f"model={meta.provider}/{meta.model}"
    )
    if meta.insufficient_reason:
        print(f"INSUFFICIENT: {meta.insufficient_reason}")
    print("\nANSWER:")
    print(result.answer)
    print("\nSOURCES:")
    if not result.sources:
        print("  (none)")
    else:
        for src in result.sources:
            print(
                f"  [{src.source_id}] {src.filing_source or 'n/a'} | "
                f"FY{src.fiscal_year or 'n/a'} | "
                f"{src.section_name or 'n/a'} | "
                f"chunk_id={src.chunk_id}"
            )
    # Sanity: every citation source_id must map onto a retrieved chunk index.
    valid_ids = set(range(1, len(result.retrieved_chunks) + 1))
    bad = [s.source_id for s in result.sources if s.source_id not in valid_ids]
    if bad:
        print(f"WARNING: fabricated/out-of-range citation ids: {bad}")
    else:
        print("CITATION CHECK: all cited source ids map to retrieved chunks")


async def _run_single(
    pipeline: RAGPipeline,
    question: str,
    *,
    filters: Optional[Dict[str, Any]],
    top_k: int,
    rerank_top_n: int,
    as_json: bool,
) -> int:
    result = await pipeline.aask(
        question,
        filters=filters,
        top_k=top_k,
        rerank_top_n=rerank_top_n,
    )
    if as_json:
        print(json.dumps(result.to_dict(), indent=2, default=str))
    else:
        _print_human(result)
    return 0


async def _run_smoke(
    pipeline: RAGPipeline,
    *,
    top_k: int,
    rerank_top_n: int,
    as_json: bool,
) -> int:
    results: List[Dict[str, Any]] = []
    for case in SMOKE_CASES:
        result = await pipeline.aask(
            case["question"],
            filters=case.get("filters"),
            top_k=top_k,
            rerank_top_n=rerank_top_n,
        )
        if as_json:
            payload = result.to_dict()
            payload["category"] = case["category"]
            results.append(payload)
        else:
            _print_human(result, category=case["category"])
    if as_json:
        print(json.dumps(results, indent=2, default=str))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="End-to-end Financial RAG: retrieve → rerank → generate"
    )
    parser.add_argument(
        "question",
        nargs="?",
        help="Natural-language question (omit when using --smoke)",
    )
    parser.add_argument(
        "--smoke",
        action="store_true",
        help="Run the five representative smoke-test categories",
    )
    parser.add_argument(
        "--filter",
        dest="filters",
        default=None,
        help="Comma-separated metadata filters, e.g. company_ticker=BA,fiscal_year=2023",
    )
    parser.add_argument("--top-k", type=int, default=None, help="Candidates per retriever")
    parser.add_argument(
        "--rerank-top-n",
        type=int,
        default=None,
        help="Reranked chunks passed to the generator",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Emit structured PipelineResult JSON",
    )
    return parser


async def async_main(argv: Optional[List[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    if not args.smoke and not args.question:
        build_parser().error("Provide a question or use --smoke")

    top_k = args.top_k or int(__import__("os").getenv("PIPELINE_TOP_K", "20"))
    rerank_top_n = args.rerank_top_n or int(
        __import__("os").getenv("PIPELINE_RERANK_TOP_N", "10")
    )
    filters = _parse_filters(args.filters)

    pipeline = RAGPipeline(top_k=top_k, rerank_top_n=rerank_top_n)
    try:
        if args.smoke:
            return await _run_smoke(
                pipeline,
                top_k=top_k,
                rerank_top_n=rerank_top_n,
                as_json=args.json,
            )
        return await _run_single(
            pipeline,
            args.question,
            filters=filters,
            top_k=top_k,
            rerank_top_n=rerank_top_n,
            as_json=args.json,
        )
    finally:
        pipeline.close()


def main(argv: Optional[List[str]] = None) -> None:
    raise SystemExit(asyncio.run(async_main(argv)))


if __name__ == "__main__":
    main()
