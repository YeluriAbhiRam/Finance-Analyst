"""
tests/test_golden_suite.py
==========================
Unit tests for shared golden-suite helpers (no network).
"""

from __future__ import annotations

from src.golden_suite import (
    extract_numbers,
    filing_sources_from_chunks,
    load_cases,
    numeric_recall_metrics,
    resolve_golden_path,
    source_metrics,
)


def test_load_cases_v3_has_fifty_queries() -> None:
    cases = load_cases(resolve_golden_path())
    assert len(cases) == 50
    assert cases[0]["id"] == 1
    assert "query" in cases[0] and "ground_truth" in cases[0]
    assert cases[0]["expected_sources"]


def test_source_metrics_basic() -> None:
    metrics = source_metrics(["ba-2023", "ba-2024"], ["ba-2023", "nvda-2024"])
    assert metrics["matched_sources"] == ["ba-2023"]
    assert metrics["source_recall"] == 0.5
    assert metrics["source_precision"] == 0.5


def test_numeric_recall_reuses_overlap_definition() -> None:
    metrics = numeric_recall_metrics(
        "Revenue was $77,794 million and loss $2,222 million.",
        "Boeing revenue was 77794 with net loss of 2222.",
    )
    assert "77794" in metrics["matched_numbers"]
    assert "2222" in metrics["matched_numbers"]
    assert metrics["numeric_recall"] == 1.0


def test_filing_sources_from_chunks_normalizes() -> None:
    chunks = [
        {"metadata": {"filing_source": "ba-2023.htm"}},
        {"metadata": {"filing_source": "Boeing-2023.pdf"}},
    ]
    assert filing_sources_from_chunks(chunks) == ["ba-2023"]


def test_extract_numbers_handles_percents() -> None:
    assert "122" in extract_numbers("grew 122%")
