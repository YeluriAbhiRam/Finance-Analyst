"""Run the finance RAG application against the curated golden query suite.

Writes both a machine-readable JSON artifact and a Markdown report to results/.

This is the **canonical evidence / agent-path** evaluator used for
``results/baseline.json``. It is intentionally separate from
``scripts/e2e_eval.py`` (retrieve → rerank → generate via ``RAGPipeline``).

Usage:
    PYTHONPATH=. .venv/bin/python scripts/golden_eval.py

Optional environment variables:
    GOLDEN_EVAL_DATASET=data/rag-golden-queries.md  # explicitly run legacy 15-query suite
    GOLDEN_EVAL_RUN_NAME=my_custom_eval_name

Without GOLDEN_EVAL_RUN_NAME, artifacts are named from the active stack, for
example:
    golden_eval_50-queries_llm-mistral-cloud_qdrant-cloud_dense_voyage-ai-cloud-embedding_voyage-ai-cloud-reranking_2026-09-22.json
"""

from __future__ import annotations

import asyncio
import json
import os
from datetime import date
from pathlib import Path
from typing import Any

from src.agent import run_agent
from src.golden_suite import (
    dataset_query_count,
    extract_numbers,
    filing_sources_from_chunks,
    load_cases as _load_cases,
    numeric_recall_metrics,
    resolve_golden_path,
    source_metrics,
)

PROJECT_ROOT = Path(__file__).resolve().parent.parent
GOLDEN_PATH = resolve_golden_path()
RESULTS_DIR = PROJECT_ROOT / "results"
RUN_DATE = date.today().isoformat()


def resolve_llm_provider() -> str:
    """Mirror the agent's provider selection without exposing credentials."""
    override = os.getenv("LLM_PROVIDER", "").strip().lower()
    if override:
        return override
    if os.getenv("AZURE_OPENAI_API_KEY"):
        return "azure-openai"
    if os.getenv("OPENAI_API_KEY"):
        return "openai"
    if os.getenv("GROQ_API_KEY"):
        return "groq"
    if os.getenv("MISTRAL_AI_STUDIO_KEY"):
        return "mistral"
    return "unconfigured"


def default_run_name() -> str:
    """Build a filename-safe run name that identifies the evaluated stack."""
    query_count = dataset_query_count(GOLDEN_PATH)
    llm = resolve_llm_provider()
    vector_store = "qdrant-cloud" if os.getenv("QDRANT_URL") else "qdrant-local"
    retrieval = os.getenv("RETRIEVAL_MODE", "hybrid").strip().lower()
    embedding = os.getenv("EMBEDDING_PROVIDER", "").strip().lower()
    if not embedding:
        embedding = (
            "azure" if os.getenv("USE_OPENAI_EMBEDDINGS", "false").lower() == "true"
            else "huggingface"
        )
    reranker = os.getenv("RERANKER_PROVIDER", "local").strip().lower()
    provider_labels = {
        "voyage": "voyage-ai-cloud",
        "azure": "azure-openai-cloud",
        "openai": "openai-cloud",
        "huggingface": "huggingface-local",
        "local": "local",
    }
    embedding_label = provider_labels.get(embedding, embedding)
    reranker_label = provider_labels.get(reranker, reranker)
    return (
        f"golden_eval_{query_count}-queries_llm-{llm}-cloud_"
        f"{vector_store}_{retrieval}_"
        f"{embedding_label}-embedding_{reranker_label}-reranking_{RUN_DATE}"
    )


RUN_NAME = os.getenv("GOLDEN_EVAL_RUN_NAME") or default_run_name()
JSON_PATH = RESULTS_DIR / f"{RUN_NAME}.json"
MARKDOWN_PATH = RESULTS_DIR / f"{RUN_NAME}.md"
PROGRESS_PATH = RESULTS_DIR / f"{RUN_NAME}_progress.json"
QUERY_TIMEOUT_SECONDS = float(os.getenv("GOLDEN_EVAL_QUERY_TIMEOUT_SECONDS", "120"))
# Optional pacing between queries — useful for rate-limited providers (e.g. Groq
# free tier). Default 0 preserves existing behavior for Azure/OpenAI runs.
QUERY_DELAY_SECONDS = float(os.getenv("GOLDEN_EVAL_QUERY_DELAY_SECONDS", "0"))


def load_cases() -> list[dict[str, Any]]:
    """Load golden cases from the configured suite path."""
    return _load_cases(GOLDEN_PATH)


async def evaluate_case(case: dict[str, Any]) -> dict[str, Any]:
    """Run one golden query and calculate provenance and numeric-recall metrics."""
    result = await run_agent(query=case["query"])
    filtered_documents = result.get("filtered_documents", [])
    generation = result.get("generation", "")

    sources = source_metrics(
        case["expected_sources"],
        filing_sources_from_chunks(filtered_documents),
    )
    numbers = numeric_recall_metrics(case["ground_truth"], generation)

    return {
        "id": case["id"],
        "title": case["title"],
        "query": case["query"],
        **sources,
        **numbers,
        "retrieved_count": len(result.get("documents", [])),
        "filtered_count": len(filtered_documents),
        "fallback_triggered": result.get("retry_count", 0) > 0,
        "generation": generation,
    }


def build_summary(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Aggregate suite-level metrics."""
    query_count = len(rows)
    error_count = sum(bool(row.get("evaluation_error")) for row in rows)
    strict_pass_count = sum(
        row["source_recall"] >= 1.0
        and row["numeric_recall"] >= 0.5
        and not row["fallback_triggered"]
        for row in rows
    )
    return {
        "eval_kind": "agent_evidence_baseline",
        "golden_file": str(GOLDEN_PATH),
        "run_date": RUN_DATE,
        "query_count": query_count,
        "error_count": error_count,
        "valid_for_baseline_comparison": error_count == 0,
        "avg_source_recall": round(sum(row["source_recall"] for row in rows) / query_count, 3),
        "avg_source_precision": round(sum(row["source_precision"] for row in rows) / query_count, 3),
        "avg_numeric_recall": round(sum(row["numeric_recall"] for row in rows) / query_count, 3),
        "strict_pass_count": strict_pass_count,
        "strict_pass_rate": round(strict_pass_count / query_count, 3),
    }


def comparison_status(summary: dict[str, Any]) -> str:
    """Return a human-readable baseline-comparison status."""
    return "Yes" if summary["valid_for_baseline_comparison"] else "No"


def row_status(row: dict[str, Any]) -> str:
    """Return a human-readable evaluation status for one row."""
    return "Error" if row.get("evaluation_error") else "OK"


def error_detail_lines(row: dict[str, Any]) -> list[str]:
    """Build optional Markdown lines describing a case evaluation failure."""
    error = row.get("evaluation_error")
    return ["", f"**Evaluation error:** {error}"] if error else []


def write_markdown(summary: dict[str, Any], rows: list[dict[str, Any]]) -> None:
    """Write a concise, readable per-query Markdown evaluation report."""
    worst_five = sorted(rows, key=lambda row: (row["source_recall"] + row["numeric_recall"], row["id"]))[:5]
    best_five = sorted(rows, key=lambda row: (row["source_recall"] + row["numeric_recall"], -row["id"]), reverse=True)[:5]

    lines = [
        "# Golden RAG Evaluation Report",
        "",
        f"**Run date:** {summary['run_date']}  ",
        f"**Golden dataset:** {GOLDEN_PATH.name}  ",
        "**Source matching:** company aliases and `.pdf`/`.htm`/`.html` extensions normalized.",
        "",
        "## Overall Results",
        "",
        "| Metric | Result |",
        "|---|---:|",
        f"| Queries evaluated | {summary['query_count']} |",
        f"| Evaluation errors | {summary['error_count']} |",
        f"| Valid for baseline comparison | {comparison_status(summary)} |",
        f"| Average source recall | {summary['avg_source_recall']:.3f} |",
        f"| Average source precision | {summary['avg_source_precision']:.3f} |",
        f"| Average numeric recall | {summary['avg_numeric_recall']:.3f} |",
        f"| Strict passes | {summary['strict_pass_count']}/{summary['query_count']} |",
        f"| Strict pass rate | {summary['strict_pass_rate']:.1%} |",
        "",
        "### Metric Definitions",
        "",
        "- **Source recall:** fraction of required filing sources retrieved after relevance grading.",
        "- **Source precision:** fraction of retrieved filing sources that were expected sources.",
        "- **Numeric recall:** fraction of numeric values in the golden answer that also appear in the generated answer.",
        "- **Strict pass:** all expected sources retrieved, numeric recall at least 0.5, and no fallback response.",
        "",
        "## Per-Query Breakdown",
        "",
        "| Q | Status | Source Recall | Source Precision | Numeric Recall | Retrieved / Kept Chunks | Fallback | Source Coverage |",
        "|---:|:---:|---:|---:|---:|---:|:---:|---:|",
    ]
    for row in sorted(rows, key=lambda row: row["id"]):
        lines.append(
            f"| {row['id']} | {row_status(row)} | "
            f"{row['source_recall']:.3f} | {row['source_precision']:.3f} | "
            f"{row['numeric_recall']:.3f} | {row['retrieved_count']} / {row['filtered_count']} | "
            f"{'Yes' if row['fallback_triggered'] else 'No'} | "
            f"{len(row['matched_sources'])}/{len(row['expected_sources'])} |"
        )

    for heading, selected_rows in (("## Lowest-Scoring Queries", worst_five), ("## Highest-Scoring Queries", best_five)):
        lines.extend(["", heading, "", "| Q | Combined Score | Source Recall | Numeric Recall | Title |", "|---:|---:|---:|---:|---|"])
        for row in selected_rows:
            score = row["source_recall"] + row["numeric_recall"]
            lines.append(
                f"| {row['id']} | {score:.3f} | {row['source_recall']:.3f} | "
                f"{row['numeric_recall']:.3f} | {row['title'].replace('|', '/')} |"
            )

    lines.extend(["", "## Query Details", ""])
    for row in sorted(rows, key=lambda row: row["id"]):
        lines.extend(
            [
                f"### Q{row['id']}: {row['title']}",
                "",
                f"**Query:** {row['query']}",
                "",
                f"**Expected sources:** {', '.join(row['expected_sources']) or 'None'}  ",
                f"**Retrieved sources:** {', '.join(row['retrieved_sources']) or 'None'}  ",
                f"**Matched sources:** {', '.join(row['matched_sources']) or 'None'}",
                "",
                f"**Metrics:** source recall {row['source_recall']:.3f}; source precision {row['source_precision']:.3f}; "
                f"numeric recall {row['numeric_recall']:.3f}; fallback {'yes' if row['fallback_triggered'] else 'no'}.",
                *error_detail_lines(row),
                "",
            ]
        )

    MARKDOWN_PATH.write_text("\n".join(lines), encoding="utf-8")


def write_progress(status: str, rows: list[dict[str, Any]], total: int) -> None:
    """Atomically persist resumable progress so interruption cannot corrupt it."""
    payload: dict[str, Any] = {
        "status": status,
        "completed": len(rows),
        "total": total,
        "rows": rows,
    }
    if rows:
        payload["summary"] = build_summary(rows)
    temporary_path = PROGRESS_PATH.with_suffix(".tmp")
    temporary_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    temporary_path.replace(PROGRESS_PATH)


async def main() -> None:
    RESULTS_DIR.mkdir(exist_ok=True)
    cases = load_cases()
    rows: list[dict[str, Any]] = []
    if PROGRESS_PATH.exists():
        saved_progress = json.loads(PROGRESS_PATH.read_text(encoding="utf-8"))
        if saved_progress.get("status") == "running":
            rows = saved_progress.get("rows", [])
            print(f"Resuming from checkpoint: {len(rows)}/{len(cases)} completed", flush=True)
    completed_ids = {row["id"] for row in rows}
    pending_cases = [case for case in cases if case["id"] not in completed_ids]
    write_progress("running", rows, len(cases))
    for index, case in enumerate(pending_cases, start=len(rows) + 1):
        print(f"[{index}/{len(cases)}] Running Q{case['id']}: {case['title']}", flush=True)
        try:
            row = await asyncio.wait_for(
                evaluate_case(case),
                timeout=QUERY_TIMEOUT_SECONDS,
            )
        except Exception as exc:
            row = {
                "id": case["id"],
                "title": case["title"],
                "query": case["query"],
                "expected_sources": sorted(set(case["expected_sources"])),
                "retrieved_sources": [],
                "matched_sources": [],
                "source_recall": 0.0,
                "source_precision": 0.0,
                "ground_truth_numbers": extract_numbers(case["ground_truth"]),
                "generated_numbers": [],
                "matched_numbers": [],
                "numeric_recall": 0.0,
                "retrieved_count": 0,
                "filtered_count": 0,
                "fallback_triggered": False,
                "generation": "",
                "evaluation_error": f"{type(exc).__name__}: {exc}",
            }
            print(f"  ERROR: {row['evaluation_error']}", flush=True)
        rows.append(row)
        write_progress("running", rows, len(cases))
        write_markdown(build_summary(rows), rows)
        print(
            f"  completed={index}/{len(cases)} | source_recall={row['source_recall']:.3f} | "
            f"numeric_recall={row['numeric_recall']:.3f}",
            flush=True,
        )
        if QUERY_DELAY_SECONDS > 0:
            await asyncio.sleep(QUERY_DELAY_SECONDS)

    summary = build_summary(rows)
    JSON_PATH.write_text(json.dumps({"summary": summary, "rows": rows}, indent=2), encoding="utf-8")
    write_markdown(summary, rows)
    write_progress("complete", rows, len(cases))
    print("\n=== SUMMARY ===")
    print(json.dumps(summary, indent=2))
    print(f"JSON: {JSON_PATH}")
    print(f"Markdown: {MARKDOWN_PATH}")


if __name__ == "__main__":
    asyncio.run(main())
