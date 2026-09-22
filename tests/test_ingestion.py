"""
tests/test_ingestion.py
=======================
Unit tests for the Phase 1 ingestion pipeline components.
Run with: pytest tests/ -v
"""

import asyncio
import json
import re
import tempfile
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from src.ingestion import (
    BM25IndexBuilder,
    DocumentChunk,
    HierarchicalSemanticChunker,
    MetadataExtractor,
    PDFParser,
)


# ─────────────────────────────────────────────────────────────────────────────
# Fixtures
# ─────────────────────────────────────────────────────────────────────────────


@pytest.fixture
def sample_10k_text() -> str:
    """Minimal synthetic 10-K-like document for unit testing."""
    return """
[PAGE_1]
NVIDIA CORPORATION
Annual Report on Form 10-K
Fiscal Year Ended January 28, 2024
(NVDA)

ITEM 1
BUSINESS

NVIDIA is a technology company that designs and manufactures graphics processing
units (GPUs) and system-on-chip units. The company operates across two segments:
Graphics and Compute & Networking.

ITEM 1A
RISK FACTORS

The company faces significant competition in the semiconductor industry.
Supply chain disruptions may adversely affect results. Export regulations
may limit sales to certain customers.

ITEM 7
MANAGEMENT'S DISCUSSION AND ANALYSIS OF FINANCIAL CONDITION

Revenue for fiscal 2024 was $26.97 billion, representing a 122% increase
year-over-year driven primarily by data center demand.

ITEM 8
FINANCIAL STATEMENTS

| Revenue        | FY2024   | FY2023   |
| ---            | ---      | ---      |
| Data Center    | $18.40B  | $4.28B   |
| Gaming         | $5.64B   | $9.07B   |
| Total          | $26.97B  | $22.09B  |
"""


@pytest.fixture
def sample_chunk() -> DocumentChunk:
    return DocumentChunk(
        chunk_id="test-uuid-1234",
        text="NVIDIA data center revenue was $18.40 billion in fiscal 2024.",
        metadata={
            "company_ticker": "NVDA",
            "fiscal_year": "2024",
            "document_type": "10-K",
            "filing_source": "NVDA_10-K_FY2024.pdf",
            "section_name": "Item 7 - MD&A",
            "chunk_index": 0,
            "char_count": 63,
        },
    )


# ─────────────────────────────────────────────────────────────────────────────
# MetadataExtractor Tests
# ─────────────────────────────────────────────────────────────────────────────


class TestMetadataExtractor:
    extractor = MetadataExtractor()

    @pytest.mark.parametrize(
        "filename, expected_ticker, expected_year",
        [
            ("NVDA_10-K_FY2024.pdf", "NVDA", "2024"),
            ("AAPL-10K-2023.pdf", "AAPL", "2023"),
            ("MSFT_2024_annual.pdf", "MSFT", "2024"),
            ("META_10K_FY2023.pdf", "META", "2023"),
        ],
    )
    def test_filename_extraction(self, filename, expected_ticker, expected_year):
        path = Path(filename)
        result = self.extractor.extract(path)
        assert result["company_ticker"] == expected_ticker
        assert result["fiscal_year"] == expected_year
        assert result["document_type"] == "10-K"

    def test_fallback_to_document_text(self):
        path = Path("0001045810-24-000010.pdf")  # SEC EDGAR CIK name
        doc_text = (
            "NVIDIA CORPORATION Common Stock (NVDA) Nasdaq "
            "fiscal year ended January 28, 2024"
        )
        result = self.extractor.extract(path, doc_text=doc_text)
        assert result["company_ticker"] == "NVDA"
        assert result["fiscal_year"] == "2024"

    def test_unknown_fallback(self):
        result = self.extractor.extract(Path("unknown_document.pdf"))
        assert result["company_ticker"] == "UNKNOWN"
        assert result["document_type"] == "10-K"

    def test_section_detection(self):
        assert "Item 7" in MetadataExtractor.detect_section(
            "ITEM 7\nManagement's Discussion and Analysis"
        )
        assert "Item 1A" in MetadataExtractor.detect_section(
            "Item 1A\nRisk Factors"
        )
        assert MetadataExtractor.detect_section("some random body text") == "Unknown Section"


# ─────────────────────────────────────────────────────────────────────────────
# PDFParser Tests (mocked — no real PDF required)
# ─────────────────────────────────────────────────────────────────────────────


class TestPDFParser:
    parser = PDFParser()

    def test_table_to_markdown(self):
        table = [
            ["Revenue", "FY2024", "FY2023"],
            ["Data Center", "$18.40B", "$4.28B"],
            ["Gaming", "$5.64B", "$9.07B"],
        ]
        md = PDFParser._table_to_markdown(table)
        assert "Revenue" in md
        assert "$18.40B" in md
        assert "---" in md

    def test_table_to_markdown_empty(self):
        assert PDFParser._table_to_markdown([]) == ""
        assert PDFParser._table_to_markdown([[]]) == ""

    def test_file_not_found(self):
        with pytest.raises(FileNotFoundError):
            self.parser.parse(Path("/nonexistent/file.pdf"))


# ─────────────────────────────────────────────────────────────────────────────
# DocumentChunk Tests
# ─────────────────────────────────────────────────────────────────────────────


class TestDocumentChunk:
    def test_to_qdrant_point_fails_without_embedding(self, sample_chunk):
        with pytest.raises(ValueError, match="no embedding"):
            sample_chunk.to_qdrant_point()

    def test_to_qdrant_point_succeeds_with_embedding(self, sample_chunk):
        sample_chunk.embedding = [0.1] * 1024
        point = sample_chunk.to_qdrant_point()
        assert point.id == "test-uuid-1234"
        assert len(point.vector) == 1024
        assert point.payload["company_ticker"] == "NVDA"
        assert point.payload["text"] == sample_chunk.text


# ─────────────────────────────────────────────────────────────────────────────
# BM25IndexBuilder Tests
# ─────────────────────────────────────────────────────────────────────────────


class TestBM25IndexBuilder:
    def _make_chunks(self, n: int = 5) -> list:
        return [
            DocumentChunk(
                chunk_id=f"chunk-{i}",
                text=f"NVIDIA data center revenue fiscal year 2024 quarterly report {i}",
                metadata={"company_ticker": "NVDA", "fiscal_year": "2024",
                          "document_type": "10-K", "section_name": "Item 7 - MD&A",
                          "chunk_index": i, "char_count": 60, "filing_source": "test.pdf"},
            )
            for i in range(n)
        ]

    def test_tokenize(self):
        tokens = BM25IndexBuilder._tokenize("Revenue grew 122% year-over-year.")
        assert "revenue" in tokens
        assert "year-over-year" in tokens
        # Punctuation stripped
        assert "122%" not in tokens

    def test_build_and_load(self, tmp_path, monkeypatch):
        # Redirect index paths to tmp_path for isolation
        monkeypatch.setattr(
            BM25IndexBuilder, "BM25_INDEX_PATH",
            tmp_path / "bm25_index.pkl",
        )
        monkeypatch.setattr(
            BM25IndexBuilder, "BM25_CORPUS_PATH",
            tmp_path / "bm25_corpus.json",
        )
        builder = BM25IndexBuilder()
        chunks = self._make_chunks(5)
        builder.add_chunks(chunks)
        builder.build_and_save()

        bm25, ids, corpus = BM25IndexBuilder.load()
        assert len(ids) == 5
        assert "chunk-0" in corpus

    def test_load_fails_without_index(self, tmp_path, monkeypatch):
        monkeypatch.setattr(
            BM25IndexBuilder, "BM25_INDEX_PATH",
            tmp_path / "missing.pkl",
        )
        with pytest.raises(FileNotFoundError):
            BM25IndexBuilder.load()
