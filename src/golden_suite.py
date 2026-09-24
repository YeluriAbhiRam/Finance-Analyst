"""
src/golden_suite.py
===================
Shared golden-query loading and metric helpers for retrieval and e2e evals.

Used by ``scripts/golden_eval.py`` (agent / evidence baseline path) and
``scripts/e2e_eval.py`` (pipeline generation path). Keeps metric definitions
identical so numbers stay comparable where concepts overlap.
"""

from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_GOLDEN_RELATIVE = "data/rag-golden-queries-v3.md"

QUERY_PATTERN = re.compile(
    r"###\s+Q(?P<qid>\d+):\s*(?P<title>.*?)\n"
    r".*?^\s*\*\s+\*\*Query\*\*:\s*(?P<query>.*?)\n"
    r".*?^\s*\*\s+\*\*Target Ground Truth Answer\*\*:\s*(?P<answer>.*?)\n"
    r"^\s*\*\s+\*\*Source Filings\*\*:\s*(?P<sources>.*?)(?:\n\s*\n|\Z)",
    re.DOTALL | re.MULTILINE,
)


def resolve_golden_path(explicit: str | None = None) -> Path:
    """Resolve the golden-query Markdown path from env or an explicit override."""
    relative = explicit or os.getenv("GOLDEN_EVAL_DATASET", DEFAULT_GOLDEN_RELATIVE)
    path = Path(relative)
    if not path.is_absolute():
        path = PROJECT_ROOT / path
    return path


def clean(text: str) -> str:
    """Collapse whitespace in text extracted from the Markdown suite."""
    return re.sub(r"\s+", " ", text).strip()


def normalize_source(source: str) -> str:
    """Normalize company filename aliases and PDF/HTML extension differences."""
    normalized = source.strip().strip("`").lower()
    normalized = normalized.replace("intl-", "intc-")
    normalized = normalized.replace("boeing-", "ba-")
    normalized = normalized.replace("nvidia-", "nvda-")
    normalized = normalized.replace("jpmorgan-", "jpm-")
    normalized = re.sub(r"_chunks\.md$", "", normalized)
    return re.sub(r"\.(pdf|htm|html|md)$", "", normalized)


def parse_sources(text: str) -> list[str]:
    """Extract source filenames from a golden query Source Filings field."""
    quoted_sources = re.findall(r"`([^`]+)`", text)
    candidates = quoted_sources or re.split(r",\s*", text)
    return [normalize_source(source) for source in candidates if source.strip()]


def extract_numbers(text: str) -> list[str]:
    """Extract normalized numerical tokens for the existing factual-recall metric."""
    tokens = re.findall(r"\$?\(?\d[\d,]*(?:\.\d+)?\)?%?", text)
    numbers: list[str] = []
    for token in tokens:
        normalized = token.replace("$", "").replace(",", "").replace("%", "")
        normalized = normalized.replace("(", "-").replace(")", "").strip()
        if normalized:
            numbers.append(normalized)
    return sorted(set(numbers))


def load_cases(golden_path: Path | None = None) -> list[dict[str, Any]]:
    """Load all evaluation cases from the golden-query Markdown document."""
    path = golden_path or resolve_golden_path()
    text = path.read_text(encoding="utf-8")
    cases: list[dict[str, Any]] = []
    for match in QUERY_PATTERN.finditer(text):
        cases.append(
            {
                "id": int(match.group("qid")),
                "title": clean(match.group("title")),
                "query": clean(match.group("query")),
                "ground_truth": clean(match.group("answer")),
                "expected_sources": parse_sources(match.group("sources")),
            }
        )
    if not cases:
        raise RuntimeError(f"No golden queries found in {path}")
    return sorted(cases, key=lambda case: case["id"])


def dataset_query_count(golden_path: Path | None = None) -> int:
    """Count query headings for artifact naming."""
    path = golden_path or resolve_golden_path()
    text = path.read_text(encoding="utf-8")
    return len(re.findall(r"^###\s+Q\d+:", text, flags=re.MULTILINE))


def source_metrics(
    expected_sources: list[str],
    retrieved_sources: list[str],
) -> dict[str, Any]:
    """Compute source recall / precision against expected filing identifiers."""
    expected = sorted(set(expected_sources))
    retrieved = sorted(set(retrieved_sources))
    matched = sorted(set(expected) & set(retrieved))
    recall = len(matched) / len(expected) if expected else 0.0
    precision = len(matched) / len(retrieved) if retrieved else 0.0
    return {
        "expected_sources": expected,
        "retrieved_sources": retrieved,
        "matched_sources": matched,
        "source_recall": round(recall, 3),
        "source_precision": round(precision, 3),
    }


def numeric_recall_metrics(ground_truth: str, generated_answer: str) -> dict[str, Any]:
    """
    Reuse the suite's existing numeric-overlap metric.

    This is not a new accuracy framework — it matches the baseline evaluator:
    fraction of numeric tokens in the golden answer that also appear in the
    generated answer.
    """
    expected_numbers = extract_numbers(ground_truth)
    generated_numbers = extract_numbers(generated_answer)
    matched_numbers = sorted(set(expected_numbers) & set(generated_numbers))
    recall = (
        len(matched_numbers) / len(expected_numbers) if expected_numbers else 0.0
    )
    return {
        "ground_truth_numbers": expected_numbers,
        "generated_numbers": generated_numbers,
        "matched_numbers": matched_numbers,
        "numeric_recall": round(recall, 3),
    }


def filing_sources_from_chunks(chunks: list[dict[str, Any]]) -> list[str]:
    """Collect normalized filing_source values from retrieved chunk dicts."""
    sources: list[str] = []
    for document in chunks:
        filing = (document.get("metadata") or {}).get("filing_source", "")
        if filing:
            sources.append(normalize_source(str(filing)))
    return sorted(set(sources))
