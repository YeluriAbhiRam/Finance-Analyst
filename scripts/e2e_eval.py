#!/usr/bin/env python3
"""End-to-end generation evaluation via RAGPipeline (not the agent path).

Pipeline under test:
    query → retrieve → rerank → generate

This evaluator is intentionally SEPARATE from ``scripts/golden_eval.py`` and
does NOT write or overwrite ``results/baseline.json`` / ``baseline.md``.

Canonical baseline (agent / evidence path):
    results/baseline.json  — frozen retrieval/evidence metrics

E2E outputs (gitignored local runs):
    results/e2e_eval_<stack>_<date>.json
    results/e2e_eval_<stack>_<date>.md

Usage:
    # Representative subset (recommended first)
    PYTHONPATH=. .venv/bin/python scripts/e2e_eval.py --limit 5

    # Full 50-query suite
    E2E_EVAL_QUERY_DELAY_SECONDS=60 PYTHONPATH=. .venv/bin/python scripts/e2e_eval.py

    # Specific query ids
    PYTHONPATH=. .venv/bin/python scripts/e2e_eval.py --ids 1,3,12,40,50
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
from datetime import date
from pathlib import Path
from typing import Any, Optional

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))
load_dotenv(PROJECT_ROOT / ".env")

from src.golden_suite import (  # noqa: E402
    dataset_query_count,
    extract_numbers,
    filing_sources_from_chunks,
    load_cases,
    numeric_recall_metrics,
    resolve_golden_path,
    source_metrics,
)
from src.pipeline import RAGPipeline  # noqa: E402

RESULTS_DIR = PROJECT_ROOT / "results"
RUN_DATE = date.today().isoformat()
GOLDEN_PATH = resolve_golden_path()

# Never point these at baseline.* — e2e artifacts use a distinct prefix.
ARTIFACT_PREFIX = "e2e_eval"


def resolve_llm_provider() -> str:
    override = os.getenv("LLM_PROVIDER", "").strip().lower()
    if override:
        return override
    if os.getenv("MISTRAL_AI_STUDIO_KEY"):
        return "mistral"
    if os.getenv("AZURE_OPENAI_API_KEY"):
        return "azure-openai"
    if os.getenv("OPENAI_API_KEY"):
        return "openai"
    if os.getenv("GROQ_API_KEY"):
        return "groq"
    return "unconfigured"


def default_run_name() -> str:
    query_count = dataset_query_count(GOLDEN_PATH)
    llm = resolve_llm_provider()
    vector_store = "qdrant-cloud" if os.getenv("QDRANT_URL") else "qdrant-local"
    retrieval = os.getenv("RETRIEVAL_MODE", "hybrid").strip().lower()
    embedding = os.getenv("EMBEDDING_PROVIDER", "voyage").strip().lower()
    reranker = os.getenv("RERANKER_PROVIDER", "voyage").strip().lower()
    return (
        f"{ARTIFACT_PREFIX}_{query_count}-queries_llm-{llm}_"
        f"{vector_store}_{retrieval}_{embedding}-embed_{reranker}-rerank_{RUN_DATE}"
    )


def citation_validity(
    sources: list[dict[str, Any]],
    retrieved_count: int,
) -> dict[str, Any]:
    """Check cited source_ids fall within the retrieved evidence set."""
    valid_ids = set(range(1, retrieved_count + 1))
    cited_ids = [int(s.get("source_id", -1)) for s in sources]
    invalid = sorted({sid for sid in cited_ids if sid not in valid_ids})
    return {
        "cited_source_ids": cited_ids,
        "invalid_citation_ids": invalid,
        "citations_valid": len(invalid) == 0,
    }


async def evaluate_case(
    pipeline: RAGPipeline,
    case: dict[str, Any],
    *,
    top_k: int,
    rerank_top_n: int,
) -> dict[str, Any]:
    """Run one golden query through RAGPipeline and record retrieval + generation fields."""
    result = await pipeline.aask(
        case["query"],
        top_k=top_k,
        rerank_top_n=rerank_top_n,
    )

    # Retrieval metrics: filings present in reranked evidence (no agent grader).
    retrieval = source_metrics(
        case["expected_sources"],
        filing_sources_from_chunks(result.retrieved_chunks),
    )
    # Generation metric: reuse the suite's existing numeric-overlap check.
    generation_metrics = numeric_recall_metrics(case["ground_truth"], result.answer)
    citations = [c.model_dump() for c in result.sources]
    cite_check = citation_validity(citations, len(result.retrieved_chunks))

    return {
        "id": case["id"],
        "title": case["title"],
        "question": case["query"],
        "ground_truth": case["ground_truth"],
        "answer": result.answer,
        "answer_markdown": result.answer_markdown,
        "status": "ok",
        "evaluation_error": None,
        # --- retrieval ---
        **retrieval,
        "retrieved_count": len(result.retrieved_chunks),
        "retrieved_chunk_ids": [c.get("chunk_id") for c in result.retrieved_chunks],
        # --- generation / e2e ---
        **generation_metrics,
        "sources": citations,
        "evidence_sufficient": result.metadata.evidence_sufficient,
        "insufficient_reason": result.metadata.insufficient_reason,
        **cite_check,
        "latency": {
            "retrieval_seconds": result.metadata.retrieval_latency_seconds,
            "generation_seconds": result.metadata.generation_latency_seconds,
            "total_seconds": result.metadata.total_latency_seconds,
        },
        "provider": result.metadata.provider,
        "model": result.metadata.model,
    }


def error_row(case: dict[str, Any], exc: BaseException) -> dict[str, Any]:
    empty_sources = source_metrics(case["expected_sources"], [])
    empty_numbers = numeric_recall_metrics(case["ground_truth"], "")
    return {
        "id": case["id"],
        "title": case["title"],
        "question": case["query"],
        "ground_truth": case["ground_truth"],
        "answer": "",
        "answer_markdown": "",
        "status": "error",
        "evaluation_error": f"{type(exc).__name__}: {exc}",
        **empty_sources,
        "retrieved_count": 0,
        "retrieved_chunk_ids": [],
        **empty_numbers,
        "sources": [],
        "evidence_sufficient": False,
        "insufficient_reason": None,
        "cited_source_ids": [],
        "invalid_citation_ids": [],
        "citations_valid": True,
        "latency": {
            "retrieval_seconds": None,
            "generation_seconds": None,
            "total_seconds": None,
        },
        "provider": "",
        "model": "",
    }


def build_summary(rows: list[dict[str, Any]]) -> dict[str, Any]:
    query_count = len(rows) or 1
    error_count = sum(row["status"] == "error" for row in rows)
    ok_rows = [row for row in rows if row["status"] == "ok"]
    n_ok = len(ok_rows) or 1

    def _avg(key: str) -> float:
        if not ok_rows:
            return 0.0
        return round(sum(row[key] for row in ok_rows) / len(ok_rows), 3)

    latencies = [
        row["latency"]["total_seconds"]
        for row in ok_rows
        if row["latency"].get("total_seconds") is not None
    ]
    avg_total_latency = round(sum(latencies) / len(latencies), 3) if latencies else None

    return {
        "eval_kind": "pipeline_e2e_generation",
        "note": (
            "Separate from results/baseline.json. "
            "Retrieval metrics use reranked pipeline chunks (no agent grader). "
            "Numeric recall reuses the existing golden-suite overlap metric."
        ),
        "canonical_baseline_untouched": True,
        "golden_file": str(GOLDEN_PATH),
        "run_date": RUN_DATE,
        "query_count": len(rows),
        "error_count": error_count,
        # 1) Retrieval metrics
        "retrieval": {
            "avg_source_recall": _avg("source_recall"),
            "avg_source_precision": _avg("source_precision"),
        },
        # 2) Generation / e2e metrics
        "generation": {
            "avg_numeric_recall": _avg("numeric_recall"),
            "evidence_sufficient_rate": round(
                sum(bool(row.get("evidence_sufficient")) for row in ok_rows) / n_ok,
                3,
            ),
            "citations_valid_rate": round(
                sum(bool(row.get("citations_valid")) for row in ok_rows) / n_ok,
                3,
            ),
            "avg_total_latency_seconds": avg_total_latency,
        },
        # Flat mirrors for quick scanning (also in nested sections above)
        "avg_source_recall": _avg("source_recall"),
        "avg_source_precision": _avg("source_precision"),
        "avg_numeric_recall": _avg("numeric_recall"),
    }


def write_markdown(
    path: Path,
    summary: dict[str, Any],
    rows: list[dict[str, Any]],
) -> None:
    lines = [
        "# E2E Pipeline Evaluation Report",
        "",
        "> **Not the canonical baseline.** See `results/baseline.md` for the "
        "frozen agent/evidence metrics (source recall 0.867 / precision 0.660 / "
        "numeric recall 0.723 / 34/50 strict).",
        "",
        f"**Run date:** {summary['run_date']}  ",
        f"**Golden dataset:** {Path(summary['golden_file']).name}  ",
        f"**Eval kind:** `{summary['eval_kind']}`  ",
        "**Pipeline:** query → retrieve → rerank → generate (`RAGPipeline`)",
        "",
        "## Retrieval Metrics",
        "",
        "| Metric | Result |",
        "|---|---:|",
        f"| Avg source recall (reranked chunks) | {summary['retrieval']['avg_source_recall']:.3f} |",
        f"| Avg source precision | {summary['retrieval']['avg_source_precision']:.3f} |",
        "",
        "## Generation / E2E Metrics",
        "",
        "| Metric | Result |",
        "|---|---:|",
        f"| Queries evaluated | {summary['query_count']} |",
        f"| Evaluation errors | {summary['error_count']} |",
        f"| Avg numeric recall (existing overlap metric) | {summary['generation']['avg_numeric_recall']:.3f} |",
        f"| Evidence-sufficient rate | {summary['generation']['evidence_sufficient_rate']:.1%} |",
        f"| Citations-valid rate | {summary['generation']['citations_valid_rate']:.1%} |",
        f"| Avg total latency (s) | {summary['generation']['avg_total_latency_seconds']} |",
        "",
        "### Metric notes",
        "",
        "- **Source recall/precision** here are measured on pipeline reranked "
        "chunks (no LLM relevance grader). They are related to—but not identical "
        "to—baseline source metrics, which use post-grader filtered documents.",
        "- **Numeric recall** reuses the baseline definition: overlap of numeric "
        "tokens between the golden answer and the generated answer.",
        "",
        "## Per-Query Breakdown",
        "",
        "| Q | Status | Src Recall | Src Prec | Num Recall | Sufficient | Citations OK | Total s |",
        "|---:|:---:|---:|---:|---:|:---:|:---:|---:|",
    ]
    for row in sorted(rows, key=lambda r: r["id"]):
        lat = row["latency"].get("total_seconds")
        lat_s = f"{lat:.2f}" if isinstance(lat, (int, float)) else "—"
        lines.append(
            f"| {row['id']} | {row['status']} | "
            f"{row['source_recall']:.3f} | {row['source_precision']:.3f} | "
            f"{row['numeric_recall']:.3f} | "
            f"{'Yes' if row.get('evidence_sufficient') else 'No'} | "
            f"{'Yes' if row.get('citations_valid') else 'No'} | {lat_s} |"
        )

    lines.extend(["", "## Query Details", ""])
    for row in sorted(rows, key=lambda r: r["id"]):
        lines.extend(
            [
                f"### Q{row['id']}: {row['title']}",
                "",
                f"**Question:** {row['question']}",
                "",
                f"**Expected sources:** {', '.join(row['expected_sources']) or 'None'}  ",
                f"**Retrieved sources:** {', '.join(row['retrieved_sources']) or 'None'}  ",
                f"**Matched sources:** {', '.join(row['matched_sources']) or 'None'}",
                "",
                f"**Latency:** {row['latency']}  ",
                f"**Evidence sufficient:** {row.get('evidence_sufficient')}  ",
                f"**Citations valid:** {row.get('citations_valid')}",
                "",
                "**Generated answer:**",
                "",
                row.get("answer") or "_(empty)_",
                "",
            ]
        )
        if row.get("evaluation_error"):
            lines.extend([f"**Error:** {row['evaluation_error']}", ""])

    path.write_text("\n".join(lines), encoding="utf-8")


def write_progress(path: Path, status: str, rows: list[dict[str, Any]], total: int) -> None:
    payload: dict[str, Any] = {
        "status": status,
        "completed": len(rows),
        "total": total,
        "rows": rows,
    }
    if rows:
        payload["summary"] = build_summary(rows)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    tmp.replace(path)


def select_cases(
    cases: list[dict[str, Any]],
    *,
    limit: Optional[int],
    ids: Optional[list[int]],
) -> list[dict[str, Any]]:
    if ids:
        id_set = set(ids)
        selected = [c for c in cases if c["id"] in id_set]
        missing = sorted(id_set - {c["id"] for c in selected})
        if missing:
            raise SystemExit(f"Unknown query ids: {missing}")
        return selected
    if limit is not None:
        return cases[: max(0, limit)]
    return cases


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="E2E generation eval via RAGPipeline (does not touch baseline.*)"
    )
    p.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Evaluate only the first N golden queries (representative subset)",
    )
    p.add_argument(
        "--ids",
        type=str,
        default=None,
        help="Comma-separated golden query ids, e.g. 1,3,12",
    )
    p.add_argument("--top-k", type=int, default=int(os.getenv("PIPELINE_TOP_K", "20")))
    p.add_argument(
        "--rerank-top-n",
        type=int,
        default=int(os.getenv("PIPELINE_RERANK_TOP_N", "10")),
    )
    p.add_argument(
        "--run-name",
        default=os.getenv("E2E_EVAL_RUN_NAME") or "",
        help="Override artifact basename (without extension)",
    )
    return p


async def async_main(argv: Optional[list[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    ids = (
        [int(x.strip()) for x in args.ids.split(",") if x.strip()]
        if args.ids
        else None
    )
    # Env fallback for limit when flag omitted
    limit = args.limit
    if limit is None and os.getenv("E2E_EVAL_LIMIT"):
        limit = int(os.getenv("E2E_EVAL_LIMIT", "0")) or None

    delay = float(os.getenv("E2E_EVAL_QUERY_DELAY_SECONDS", "0"))
    timeout = float(os.getenv("E2E_EVAL_QUERY_TIMEOUT_SECONDS", "180"))

    run_name = args.run_name.strip() or default_run_name()
    if run_name.startswith("baseline") or run_name in {"baseline", "baseline.json"}:
        raise SystemExit(
            "Refusing to use a baseline-* run name. E2E artifacts must stay "
            "separate from results/baseline.json."
        )
    if not run_name.startswith(ARTIFACT_PREFIX):
        run_name = f"{ARTIFACT_PREFIX}_{run_name}"

    json_path = RESULTS_DIR / f"{run_name}.json"
    md_path = RESULTS_DIR / f"{run_name}.md"
    progress_path = RESULTS_DIR / f"{run_name}_progress.json"

    RESULTS_DIR.mkdir(exist_ok=True)
    all_cases = load_cases(GOLDEN_PATH)
    cases = select_cases(all_cases, limit=limit, ids=ids)

    rows: list[dict[str, Any]] = []
    if progress_path.exists():
        saved = json.loads(progress_path.read_text(encoding="utf-8"))
        if saved.get("status") == "running":
            rows = saved.get("rows", [])
            print(f"Resuming checkpoint: {len(rows)}/{len(cases)}", flush=True)

    completed_ids = {row["id"] for row in rows}
    pending = [c for c in cases if c["id"] not in completed_ids]

    pipeline = RAGPipeline(top_k=args.top_k, rerank_top_n=args.rerank_top_n)
    write_progress(progress_path, "running", rows, len(cases))
    try:
        for index, case in enumerate(pending, start=len(rows) + 1):
            print(
                f"[{index}/{len(cases)}] Q{case['id']}: {case['title']}",
                flush=True,
            )
            try:
                row = await asyncio.wait_for(
                    evaluate_case(
                        pipeline,
                        case,
                        top_k=args.top_k,
                        rerank_top_n=args.rerank_top_n,
                    ),
                    timeout=timeout,
                )
            except Exception as exc:
                row = error_row(case, exc)
                print(f"  ERROR: {row['evaluation_error']}", flush=True)
            rows.append(row)
            summary = build_summary(rows)
            write_progress(progress_path, "running", rows, len(cases))
            write_markdown(md_path, summary, rows)
            print(
                f"  src_recall={row['source_recall']:.3f} | "
                f"num_recall={row['numeric_recall']:.3f} | "
                f"sufficient={row.get('evidence_sufficient')} | "
                f"latency={row['latency'].get('total_seconds')}",
                flush=True,
            )
            if delay > 0:
                await asyncio.sleep(delay)
    finally:
        pipeline.close()

    summary = build_summary(rows)
    payload = {
        "summary": summary,
        "rows": rows,
        "baseline_reference": {
            "path": "results/baseline.json",
            "avg_source_recall": 0.867,
            "avg_source_precision": 0.660,
            "avg_numeric_recall": 0.723,
            "strict_passes": "34/50",
            "note": "Canonical baseline is unchanged by this script.",
        },
    }
    json_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    write_markdown(md_path, summary, rows)
    write_progress(progress_path, "complete", rows, len(cases))

    print("\n=== E2E SUMMARY (not baseline) ===")
    print(json.dumps(summary, indent=2))
    print(f"JSON: {json_path}")
    print(f"Markdown: {md_path}")
    print("Canonical baseline untouched: results/baseline.json / baseline.md")
    return 0


def main(argv: Optional[list[str]] = None) -> None:
    raise SystemExit(asyncio.run(async_main(argv)))


if __name__ == "__main__":
    main()
