"""
src/ingestion.py
================
Multi-Agent Corrective RAG Platform — Phase 1, Week 1
SEC 10-K Financial Filing Ingestion Pipeline

Pipeline Flow:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
 PDF Files  (RAW_DATA_DIR)
     │
     ▼
 PDFParser  (pdfplumber)
     ├── Dense text extraction  — page-by-page with coordinates
     └── Table extraction       — serialised to Markdown
     │
     ▼
 SectionDetector  (regex — SEC 10-K Item boundaries)
     │  Splits the document into Item 1, Item 7 (MD&A), Item 8, etc.
     │  Prevents section text from bleeding across chunk boundaries.
     │
     ▼
 HierarchicalSemanticChunker
     ├── Phase 1 (Structural): section boundary splits
     └── Phase 2 (Semantic): LangChain SemanticChunker groups sentences
                              by cosine similarity → natural topic breaks
     │
     ▼
 MetadataExtractor
     ├── company_ticker  (from filename regex or document text)
     ├── fiscal_year     (from filename regex or document text)
     ├── document_type   (hardcoded "10-K")
     └── section_name    (e.g., "Item 7 - MD&A")
     │
     ▼
 EmbeddingModel  (BAAI/bge-large-en-v1.5 or OpenAI text-embedding-3-small)
     │
     ▼
 ┌──────────────────────┬────────────────────────────────────┐
 ▼                      ▼                                    ▼
QdrantIndexer      BM25IndexBuilder                 ProcessedDump
(dense vectors)    (sparse lexical — Phase 2 ready) (data/processed/)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Design Decisions
───────────────
• pdfplumber over PyMuPDF / pdfminer:  Best-in-class table coordinate
  detection for structured financial statements (income statement, balance
  sheet).  Tables are serialised to Markdown so the LLM can reason about
  cell values naturally during retrieval.

• Hierarchical → Semantic chunking:  Fixed-size char splits destroy
  financial context (a revenue figure split from its footnote).  Semantic
  chunking respects sentence structure AND section boundaries.

• BM25 placeholder:  Phase 2 will fuse BM25 scores with Qdrant dense
  scores via Reciprocal Rank Fusion (RRF), then re-rank with a cross-
  encoder (e.g., cross-encoder/ms-marco-MiniLM-L-6-v2).

• UUID-stable chunk IDs:  Qdrant upsert is idempotent — re-running
  ingestion updates existing points rather than creating duplicates.

• asyncio + ThreadPoolExecutor:  PDF parsing and embedding inference are
  CPU/IO-bound.  run_in_executor keeps the event loop responsive while
  the Semaphore prevents OOM from too many concurrent model loads.
"""

# ─── Standard Library ─────────────────────────────────────────────────────────
import asyncio
import json
import logging
import os
import pickle
import re
import uuid
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

# ─── Third-Party: PDF Parsing ─────────────────────────────────────────────────
import pdfplumber  # robust layout-aware PDF parser; pip install pdfplumber

# ─── Third-Party: Chunking ────────────────────────────────────────────────────
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_experimental.text_splitter import SemanticChunker  # semantic breakpoints

# ─── Third-Party: Embeddings ──────────────────────────────────────────────────
from langchain_huggingface import HuggingFaceEmbeddings   # BAAI/bge-large-en-v1.5
from langchain_openai import AzureOpenAIEmbeddings         # Azure text-embedding-3-small

# ─── Third-Party: Vector Database ────────────────────────────────────────────
from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance,
    HnswConfigDiff,
    OptimizersConfigDiff,
    PointStruct,
    VectorParams,
)

# ─── Third-Party: Sparse Retrieval (BM25) ────────────────────────────────────
from rank_bm25 import BM25Okapi  # pip install rank-bm25

# ─── Third-Party: Environment ────────────────────────────────────────────────
from dotenv import load_dotenv

# ─────────────────────────────────────────────────────────────────────────────
# 0.  Bootstrap — load .env, configure logging
# ─────────────────────────────────────────────────────────────────────────────

load_dotenv()  # reads .env → os.environ (AZURE_OPENAI_API_KEY, USE_OPENAI_EMBEDDINGS, …)

# Structured logging format — essential for production observability.
# In a deployed service, replace with a JSON formatter (e.g., python-json-logger).
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    datefmt="%Y-%m-%dT%H:%M:%S",
)
logger = logging.getLogger("rag.ingestion")

# ─────────────────────────────────────────────────────────────────────────────
# 1.  Configuration — import from config.settings with safe fallbacks
# ─────────────────────────────────────────────────────────────────────────────

try:
    from config.settings import (
        AZURE_EMBED_DEPLOYMENT,
        AZURE_OPENAI_API_VERSION,
        AZURE_OPENAI_ENDPOINT,
        EMBEDDING_DIM,
        EMBEDDING_MODEL,
        INDEX_DIR,
        MAX_CONCURRENT_PDFS,
        PROCESSED_DATA_DIR,
        QDRANT_COLLECTION_NAME,
        QDRANT_PATH,
        RAW_DATA_DIR,
        SEMANTIC_BREAKPOINT_THRESHOLD_AMOUNT,
        SEMANTIC_BREAKPOINT_THRESHOLD_TYPE,
        USE_OPENAI_EMBEDDINGS,
    )
except ImportError:
    # Fallback defaults — allows running the script standalone without the config package.
    logger.warning("config.settings not found — using hardcoded defaults.")
    RAW_DATA_DIR = Path(
        "/Users/abhiram/Desktop/Data Storage Folders/Annual Reports"
    )
    PROCESSED_DATA_DIR = Path("data/processed")
    INDEX_DIR = Path("data/index")
    QDRANT_PATH = "data/qdrant_local"
    QDRANT_COLLECTION_NAME = "sec_10k_filings"
    EMBEDDING_MODEL = "BAAI/bge-large-en-v1.5"
    USE_OPENAI_EMBEDDINGS = False
    EMBEDDING_DIM = 1024          # BGE-large-en-v1.5 → 1024 dims
    AZURE_EMBED_DEPLOYMENT = ""
    AZURE_OPENAI_ENDPOINT = ""
    AZURE_OPENAI_API_VERSION = ""
    MAX_CONCURRENT_PDFS = 4
    SEMANTIC_BREAKPOINT_THRESHOLD_TYPE = "percentile"
    SEMANTIC_BREAKPOINT_THRESHOLD_AMOUNT = 95.0

# ─────────────────────────────────────────────────────────────────────────────
# 2.  Data Model
# ─────────────────────────────────────────────────────────────────────────────


@dataclass
class DocumentChunk:
    """
    Canonical data unit that flows through the ingestion pipeline.

    Each instance represents one semantically coherent passage extracted
    from a 10-K filing, enriched with metadata and a dense embedding vector.

    Attributes:
        chunk_id      UUID v4 — stable, collision-free identifier used as
                      the Qdrant point ID.  UUID format is required by Qdrant
                      when using string IDs.
        text          Raw chunk text (may include serialised Markdown tables).
        metadata      Structured metadata dict attached to the Qdrant payload
                      and used for metadata-filtered hybrid search.
        embedding     Dense float vector; populated by the embedding step.
                      Excluded from repr to avoid flooding logs.
    """

    chunk_id: str
    text: str
    metadata: Dict[str, Any]
    embedding: Optional[List[float]] = field(default=None, repr=False)

    def to_qdrant_point(self) -> PointStruct:
        """
        Convert to a Qdrant PointStruct ready for client.upsert().

        Raises:
            ValueError: If embed() has not been called yet.
        """
        if self.embedding is None:
            raise ValueError(
                f"Chunk {self.chunk_id} has no embedding. "
                "Call embed_documents() before upsert."
            )
        return PointStruct(
            id=self.chunk_id,
            vector=self.embedding,
            # Qdrant payload = filterable metadata + the full chunk text
            # (text stored in payload lets retrieval return it without a
            #  separate document store lookup)
            payload={**self.metadata, "text": self.text},
        )


# ─────────────────────────────────────────────────────────────────────────────
# 3.  PDF Parser — pdfplumber with Table-Aware Extraction
# ─────────────────────────────────────────────────────────────────────────────


class PDFParser:
    """
    Extracts text and structured tables from SEC 10-K PDF files.

    Why pdfplumber?
    ───────────────
    10-K filings mix narrative prose with complex financial tables
    (income statements, segment disclosures, etc.).  pdfplumber uses
    precise bounding-box detection to:
      1. Identify table regions on each page.
      2. Parse cells, preserving row/column structure.
      3. Extract surrounding text separately so the two never collide.

    Tables are serialised to Markdown so the downstream LLM can reason
    over cell values as plain text without losing structure.
    """

    # ── Table → Markdown serialiser ──────────────────────────────────────────

    @staticmethod
    def _table_to_markdown(table: List[List[Optional[str]]]) -> str:
        """
        Convert a pdfplumber table (list-of-rows of strings) to a Markdown
        table string.

        Rules:
          • None / empty cells → "-"
          • First row is treated as the header row.
          • A separator row (---) is inserted between header and body.

        Example output:
            | Revenue | 2024   | 2023   |
            | ---     | ---    | ---    |
            | Net     | $26.9B | $22.1B |
        """
        if not table or not table[0]:
            return ""

        # Normalise every cell: strip whitespace, replace missing with "-"
        rows = [
            [str(cell).strip() if cell else "-" for cell in row]
            for row in table
        ]
        header = rows[0]
        separator = ["---"] * len(header)
        body = rows[1:]

        lines = [
            "| " + " | ".join(header) + " |",
            "| " + " | ".join(separator) + " |",
        ]
        for row in body:
            # Pad short rows to match header width (some PDFs have ragged tables)
            padded = row + ["-"] * max(0, len(header) - len(row))
            lines.append("| " + " | ".join(padded[: len(header)]) + " |")

        return "\n".join(lines)

    # ── Main parse method ─────────────────────────────────────────────────────

    def parse(self, pdf_path: Path) -> Tuple[str, Dict[int, str]]:
        """
        Parse an entire PDF into text, preserving tables as Markdown.

        Algorithm per page:
          1. Detect and extract tables → serialise to Markdown.
          2. Extract remaining paragraph text (pdfplumber crops table bboxes
             automatically when using page.extract_text() after find_tables()).
          3. Concatenate: [paragraph text]  [TABLE_START] ... [TABLE_END]
          4. Tag each page with [PAGE_N] for provenance tracking.

        Args:
            pdf_path:  Absolute path to the PDF file.

        Returns:
            full_text:   Full document text with [PAGE_N] tags (used for
                         section detection and chunking).
            page_texts:  {page_num: text_for_page} mapping (for future
                         page-level provenance metadata).

        Raises:
            FileNotFoundError: PDF path does not exist.
            ValueError:        PDF is corrupted, encrypted, or unparseable.
        """
        if not pdf_path.exists():
            raise FileNotFoundError(f"PDF not found: {pdf_path}")

        page_texts: Dict[int, str] = {}
        full_text_parts: List[str] = []

        try:
            with pdfplumber.open(str(pdf_path)) as pdf:
                logger.info(
                    f"Parsing '{pdf_path.name}' — {len(pdf.pages)} pages"
                )

                for page_num, page in enumerate(pdf.pages, start=1):
                    page_parts: List[str] = []

                    # ── 3a: Extract tables ────────────────────────────────────
                    try:
                        raw_tables = page.extract_tables(
                            table_settings={
                                "vertical_strategy": "lines",
                                "horizontal_strategy": "lines",
                            }
                        )
                        for raw_table in raw_tables:
                            md = self._table_to_markdown(raw_table)
                            if md.strip():
                                page_parts.append(
                                    f"\n[TABLE_START]\n{md}\n[TABLE_END]\n"
                                )
                    except Exception as exc:
                        # Table parsing failure is non-fatal — log at DEBUG
                        logger.debug(
                            f"Table extraction failed on page {page_num}: {exc}"
                        )

                    # ── 3b: Extract remaining text ────────────────────────────
                    try:
                        text = (
                            page.extract_text(x_tolerance=3, y_tolerance=3) or ""
                        )
                        if text.strip():
                            # Insert text before the tables for natural reading order
                            page_parts.insert(0, text)
                    except Exception as exc:
                        logger.debug(
                            f"Text extraction failed on page {page_num}: {exc}"
                        )

                    page_text = "\n".join(page_parts).strip()
                    page_texts[page_num] = page_text

                    if page_text:
                        full_text_parts.append(f"[PAGE_{page_num}]\n{page_text}")

        except (pdfplumber.utils.exceptions.PdfminerException, Exception) as exc:
            # Catches: corrupted PDF, password-protected, truncated file, etc.
            raise ValueError(
                f"Failed to parse '{pdf_path.name}': {exc}"
            ) from exc

        full_text = "\n\n".join(full_text_parts)
        logger.info(
            f"Parsed '{pdf_path.name}' — "
            f"{len(page_texts)} pages, {len(full_text):,} chars"
        )
        return full_text, page_texts


# ─────────────────────────────────────────────────────────────────────────────
# 3b.  HTML Parser — BeautifulSoup-based extraction for SEC .htm filings
# ─────────────────────────────────────────────────────────────────────────────


class HTMLParser:
    """
    Extracts clean text and financial tables from native SEC 10-K HTML filings.

    Why not pdfplumber here?
    ────────────────────────
    When SEC 10-K filings are printed to PDF from the browser-based EDGAR
    viewer, pdfplumber only sees the viewer's chrome (nav, TOC, signatures)
    because the viewer uses iframes / dynamic rendering.  Parsing the native
    .htm filing directly with BeautifulSoup gives us every byte of the actual
    document text and preserves table structure without coordinate-space issues.

    Output contract:
        Returns (full_text, page_texts) with the same types as PDFParser.parse()
        so that the downstream IngestionPipeline._process_file_sync() can treat
        both parsers interchangeably.  HTML filings have no page numbers, so
        page_texts is always {1: full_text}.
    """

    # Tags whose entire subtree should be deleted before text extraction.
    _STRIP_TAGS = {"script", "style", "noscript", "meta", "link",
                   "nav", "header", "footer", "iframe"}

    # CSS class fragments that indicate navigation / boilerplate divs.
    # Any element whose class attribute contains one of these strings is removed.
    _STRIP_CLASS_FRAGMENTS = {
        "nav", "navigation", "breadcrumb", "sidebar", "toc", "footer",
        "header", "toolbar", "menu",
    }

    @staticmethod
    def _html_table_to_markdown(table_tag) -> str:
        """
        Convert a BeautifulSoup <table> element to a Markdown table string.

        Handles:
          • <th> and <td> cells
          • colspan is ignored (content still extracted)
          • Empty/None cells → "-"
        """
        rows = []
        for tr in table_tag.find_all("tr"):
            cells = [
                (td.get_text(separator=" ", strip=True) or "-")
                for td in tr.find_all(["th", "td"])
            ]
            if cells:
                rows.append(cells)

        if not rows:
            return ""

        # Normalise row widths
        max_cols = max(len(r) for r in rows)
        rows = [r + ["-"] * (max_cols - len(r)) for r in rows]

        header = rows[0]
        separator = ["---"] * len(header)
        body = rows[1:]

        lines = [
            "| " + " | ".join(header) + " |",
            "| " + " | ".join(separator) + " |",
        ]
        for row in body:
            lines.append("| " + " | ".join(row[: len(header)]) + " |")

        return "\n".join(lines)

    def parse(self, htm_path: Path) -> Tuple[str, Dict[int, str]]:
        """
        Parse a native SEC 10-K .htm file into clean text.

        Algorithm:
          1. Read raw HTML, parse with lxml (fast, tolerant of malformed HTML).
          2. Strip navigation, script, style subtrees.
          3. Replace every <table> in-place with its Markdown representation
             so that table data is preserved as readable text in the flow.
          4. Extract remaining text with newline separators.
          5. Collapse excessive whitespace while preserving paragraph breaks.

        Args:
            htm_path:  Path to the .htm file.

        Returns:
            (full_text, {1: full_text}) — same contract as PDFParser.parse().

        Raises:
            FileNotFoundError: File does not exist.
            ValueError:        File cannot be parsed.
        """
        if not htm_path.exists():
            raise FileNotFoundError(f"HTML filing not found: {htm_path}")

        try:
            from bs4 import BeautifulSoup, NavigableString
        except ImportError as exc:
            raise RuntimeError(
                "beautifulsoup4 is required for HTML parsing. "
                "Run: pip install beautifulsoup4 lxml"
            ) from exc

        try:
            raw = htm_path.read_bytes()
            # html.parser handles inline XBRL (iXBRL) filings correctly.
            # SEC 10-Ks filed after ~2020 are iXBRL documents; lxml misreads
            # the XBRL namespace elements and produces zero <p> tags.
            import warnings as _warnings
            try:
                from bs4 import XMLParsedAsHTMLWarning
                _warnings.filterwarnings("ignore", category=XMLParsedAsHTMLWarning)
            except ImportError:
                pass
            soup = BeautifulSoup(raw, "html.parser")
        except Exception as exc:
            raise ValueError(f"Failed to parse HTML '{htm_path.name}': {exc}") from exc

        # ── Step 2: Strip boilerplate subtrees ────────────────────────────────
        # Remove iXBRL metadata blocks first — these contain XBRL taxonomy
        # references, CIK numbers, and FASB namespace URLs, not readable prose.
        for tag in soup.find_all(["ix:header", "ix:hidden", "xbrli:xbrl"]):
            tag.decompose()
        for tag in soup.find_all(self._STRIP_TAGS):
            tag.decompose()

        # Remove elements with navigation/sidebar CSS classes
        for tag in soup.find_all(True):
            classes = " ".join(tag.get("class") or []).lower()
            if any(frag in classes for frag in self._STRIP_CLASS_FRAGMENTS):
                tag.decompose()

        # ── Step 3: Convert tables → Markdown in-place ────────────────────────
        for table in soup.find_all("table"):
            md = self._html_table_to_markdown(table)
            if md.strip():
                placeholder = soup.new_tag("p")
                placeholder.string = f"\n[TABLE_START]\n{md}\n[TABLE_END]\n"
                table.replace_with(placeholder)
            else:
                table.decompose()

        # ── Step 4: Extract text ───────────────────────────────────────────────
        # Use newline separator so block elements produce natural paragraph breaks
        raw_text = soup.get_text(separator="\n")

        # ── Step 5: Collapse whitespace ────────────────────────────────────────
        # Keep paragraph breaks (2+ newlines) but collapse runs of blanks
        import re as _re
        # Remove lines that are pure whitespace
        lines = [ln.strip() for ln in raw_text.splitlines()]
        # Collapse 3+ consecutive blank lines to 2
        cleaned_lines: list = []
        blank_run = 0
        for ln in lines:
            if ln == "":
                blank_run += 1
                if blank_run <= 2:
                    cleaned_lines.append("")
            else:
                blank_run = 0
                cleaned_lines.append(ln)

        full_text = "\n".join(cleaned_lines).strip()

        logger.info(
            f"Parsed '{htm_path.name}' — {len(full_text):,} chars "
            f"({len(full_text)//1000}k)"
        )
        return full_text, {1: full_text}


# ─────────────────────────────────────────────────────────────────────────────
# 4.  Metadata Extractor — Ticker, Fiscal Year, Section
# ─────────────────────────────────────────────────────────────────────────────

# Curated set of common tickers — used to validate filename-extracted candidates.
# Extend this set as more companies are added to the corpus.
# Full company-name → ticker for filenames like nvidia-2024.pdf
_COMPANY_NAME_TO_TICKER: Dict[str, str] = {
    "nvidia": "NVDA",
    "apple": "AAPL",
    "microsoft": "MSFT",
    "alphabet": "GOOGL",
    "google": "GOOGL",
    "amazon": "AMZN",
    "meta": "META",
    "tesla": "TSLA",
    "jpmorgan": "JPM",
    "berkshire": "BRK",
    "salesforce": "CRM",
    "amd": "AMD",
    "intel": "INTC",
    "qualcomm": "QCOM",
    "broadcom": "AVGO",
}

KNOWN_TICKERS = {
    "NVDA", "AAPL", "MSFT", "GOOGL", "GOOG", "AMZN", "META",
    "TSLA", "NFLX", "AMD", "INTC", "QCOM", "AVGO", "TSM",
    "JPM", "BAC", "GS", "MS", "WFC", "C", "BRK",
    "ORCL", "IBM", "SAP", "CRM", "NOW", "ADBE", "SNOW",
    "JNJ", "PFE", "UNH", "LLY", "MRK",
    "XOM", "CVX", "COP", "SLB",
    "BA", "CAT", "GE", "HON", "MMM",
    "WMT", "TGT", "COST", "HD", "LOW",
}

# SEC 10-K standard section headers — used for both section detection and
# hierarchical chunking.  Regex keys are case-insensitive.
#
# IMPORTANT — lookahead uses [ \t]* (horizontal whitespace only), NOT \s*.
# Using \s* would also match \n, causing "ITEM 7\nText..." to fail because
# \s* consumes the newline and the first letter of the next line then satisfies
# [a-zA-Z\d], making the negative lookahead reject a valid header.
SEC_10K_SECTIONS: Dict[str, str] = {
    r"item\s+1(?![ \t]*[a-zA-Z])": "Item 1 - Business",
    r"item\s+1a":                   "Item 1A - Risk Factors",
    r"item\s+1b":                   "Item 1B - Unresolved Staff Comments",
    r"item\s+2(?![ \t]*[a-zA-Z\d])": "Item 2 - Properties",
    r"item\s+3(?![ \t]*[a-zA-Z\d])": "Item 3 - Legal Proceedings",
    r"item\s+4(?![ \t]*[a-zA-Z\d])": "Item 4 - Mine Safety",
    r"item\s+5(?![ \t]*[a-zA-Z\d])": "Item 5 - Market for Common Equity",
    r"item\s+6(?![ \t]*[a-zA-Z\d])": "Item 6 - Selected Financial Data",
    r"item\s+7(?![ \t]*[a-zA-Z\d])": "Item 7 - MD&A",
    r"item\s+7a":                    "Item 7A - Quantitative Market Risk",
    r"item\s+8(?![ \t]*[a-zA-Z\d])": "Item 8 - Financial Statements",
    r"item\s+9(?![ \t]*[a-zA-Z\d])": "Item 9 - Accountant Changes",
    r"item\s+9a":                    "Item 9A - Controls & Procedures",
    r"item\s+9b":                    "Item 9B - Other Information",
    r"item\s+10(?![ \t]*\d)":        "Item 10 - Directors & Officers",
    r"item\s+11(?![ \t]*\d)":        "Item 11 - Executive Compensation",
    r"item\s+12(?![ \t]*\d)":        "Item 12 - Security Ownership",
    r"item\s+13(?![ \t]*\d)":        "Item 13 - Related Transactions",
    r"item\s+14(?![ \t]*\d)":        "Item 14 - Principal Accountant Fees",
    r"item\s+15(?![ \t]*\d)":        "Item 15 - Exhibits & Signatures",
}

# Pre-compile section patterns once at import time for performance
COMPILED_SECTION_PATTERNS: Dict[re.Pattern, str] = {
    re.compile(pat, re.IGNORECASE): name
    for pat, name in SEC_10K_SECTIONS.items()
}


class MetadataExtractor:
    """
    Extracts structured metadata from PDF filenames and document text.

    Extraction priority:
        filename → first 5 000 chars of document text → "UNKNOWN"

    Supported filename patterns (case-insensitive):
        NVDA_10-K_FY2024.pdf
        AAPL-10K-2023.pdf
        MSFT_Annual_Report_2024.pdf
        nvidia_2024_10k.pdf
        0001045810-24-000010.pdf   (SEC EDGAR CIK-based name — ticker from text)
    """

    # Ticker extraction patterns — ranked most-specific to least-specific
    _TICKER_FROM_STEM = [
        re.compile(r"^([A-Z]{1,5})[-_]10[-_]?K", re.IGNORECASE),          # AAPL-10K-2023
        re.compile(r"^([A-Z]{1,5})[-_](?:fy)?\d{4}", re.IGNORECASE),       # AAPL-2023 / NVDA_FY2024
        re.compile(r"^([A-Z]{1,5})\b"),                                      # AAPL_annual_2023
        re.compile(r"^([A-Za-z]{2,20})[-_](?:fy)?(?:20\d{2})", re.IGNORECASE),  # nvidia-2024 (full name)
    ]

    # Fiscal year extraction patterns — ranked most-specific to least-specific
    _YEAR_FROM_STEM = [
        re.compile(r"(?:fy|fiscal[_\s]?year[_\s]?)(\d{4})", re.IGNORECASE),
        re.compile(r"[-_](20\d{2})[-_.]"),
        re.compile(r"(20\d{2})"),
    ]

    # Fallback patterns that search document text (first few thousand chars)
    _TICKER_FROM_TEXT = re.compile(
        r"\(([A-Z]{1,5})\)\s*(?:common\s+stock|nasdaq|nyse|inc\.?)",
        re.IGNORECASE,
    )
    _YEAR_FROM_TEXT = re.compile(
        r"fiscal\s+(?:year\s+)?(?:ended?|ending)\s+(?:\w+\s+\d+,\s*)?(20\d{2})",
        re.IGNORECASE,
    )

    def extract(self, pdf_path: Path, doc_text: str = "") -> Dict[str, str]:
        """
        Extract company_ticker, fiscal_year, document_type, filing_source.

        Args:
            pdf_path:  Path to the source PDF.
            doc_text:  First N characters of document text (for fallback parsing).

        Returns:
            metadata dict with keys:
                company_ticker  — e.g. "NVDA"
                fiscal_year     — e.g. "2024"
                document_type   — always "10-K"
                filing_source   — original filename (provenance)
        """
        stem = pdf_path.stem  # filename without extension

        # ── Ticker extraction ──────────────────────────────────────────────────
        ticker = "UNKNOWN"
        for pattern in self._TICKER_FROM_STEM:
            m = pattern.search(stem)
            if m:
                candidate = m.group(1).upper()
                # Direct ticker match (≤5 uppercase letters)
                if candidate in KNOWN_TICKERS or (
                    candidate.isalpha() and len(candidate) <= 5
                ):
                    ticker = candidate
                    break
                # Full company-name match (e.g. "NVIDIA" → "NVDA")
                mapped = _COMPANY_NAME_TO_TICKER.get(candidate.lower())
                if mapped:
                    ticker = mapped
                    break

        if ticker == "UNKNOWN" and doc_text:
            m = self._TICKER_FROM_TEXT.search(doc_text[:4000])
            if m:
                ticker = m.group(1).upper()

        # ── Fiscal year extraction ─────────────────────────────────────────────
        fiscal_year = "UNKNOWN"
        for pattern in self._YEAR_FROM_STEM:
            m = pattern.search(stem)
            if m:
                fiscal_year = m.group(1)
                break

        if fiscal_year == "UNKNOWN" and doc_text:
            m = self._YEAR_FROM_TEXT.search(doc_text[:6000])
            if m:
                fiscal_year = m.group(1)

        return {
            "company_ticker": ticker,
            "fiscal_year": fiscal_year,
            "document_type": "10-K",
            "filing_source": pdf_path.name,
        }

    @staticmethod
    def detect_section(text: str) -> str:
        """
        Identify which 10-K section a given chunk of text belongs to.

        Only inspects the first 200 characters (section headers appear at
        the start of a section, not scattered throughout the body).

        Returns the section label string (e.g. "Item 7 - MD&A"),
        or "Unknown Section" if no match is found.
        """
        preview = text[:200]
        for compiled_pat, name in COMPILED_SECTION_PATTERNS.items():
            if compiled_pat.search(preview):
                return name
        return "Unknown Section"


# ─────────────────────────────────────────────────────────────────────────────
# 5.  Hierarchical Semantic Chunker
# ─────────────────────────────────────────────────────────────────────────────


class HierarchicalSemanticChunker:
    """
    Two-phase chunking strategy tuned for SEC 10-K financial filings.

    Phase 1 — Hierarchical (Structure-Aware)
    ─────────────────────────────────────────
    Split the full document text at detected 10-K section boundaries
    (Item 1, Item 1A, Item 7, Item 8, …).  This preserves the document
    hierarchy so MD&A text never pollutes Business Description text.

    Phase 2 — Semantic (Meaning-Aware)
    ────────────────────────────────────
    Within each section, apply LangChain's SemanticChunker.  It:
      1. Splits the section into individual sentences.
      2. Encodes sentences with the embedding model.
      3. Computes cosine similarity between consecutive sentence pairs.
      4. Inserts a chunk boundary wherever similarity drops below the
         configured percentile threshold — i.e., where the topic shifts.

    Why not RecursiveCharacterTextSplitter?
    ────────────────────────────────────────
    Fixed-size character splits aggressively truncate mid-sentence at
    arbitrary boundaries.  A revenue figure can end up in a different
    chunk than the footnote that explains it, destroying the retrieval
    signal needed for accurate financial Q&A.

    Fallback
    ────────
    Very large sections (>100 k chars) can overwhelm SemanticChunker's
    sentence-level embedding step.  A RecursiveCharacterTextSplitter
    with generous overlap is used as a graceful fallback.
    """

    # Heuristic: headers are short lines (< 120 chars).  Longer matches are
    # likely in-body mentions ("see Item 7 discussion below"), not true headers.
    _MAX_HEADER_LINE_LEN = 120

    def __init__(self, embedding_model) -> None:
        """
        Args:
            embedding_model:  A LangChain Embeddings instance.  SemanticChunker
                              uses it internally to compute breakpoints.
        """
        # Primary chunker — uses embedding model to detect semantic breakpoints
        self._semantic = SemanticChunker(
            embeddings=embedding_model,
            breakpoint_threshold_type=SEMANTIC_BREAKPOINT_THRESHOLD_TYPE,
            breakpoint_threshold_amount=SEMANTIC_BREAKPOINT_THRESHOLD_AMOUNT,
        )

        # Fallback chunker — rule-based, used when semantic chunker fails/OOMs
        self._fallback = RecursiveCharacterTextSplitter(
            chunk_size=1_500,
            chunk_overlap=200,
            separators=["\n\n", "\n", ". ", "! ", "? ", " ", ""],
        )

    # ── Phase 1: Structural splitting ─────────────────────────────────────────

    def _split_into_sections(
        self, full_text: str
    ) -> List[Tuple[str, str]]:
        """
        Find all 10-K section boundaries and slice the document text.

        Algorithm:
          1. Search for every compiled section pattern in the full text.
          2. Accept only matches whose surrounding line is short
             (< _MAX_HEADER_LINE_LEN chars) — genuine headers, not in-body refs.
          3. Sort by character position; deduplicate (keep first occurrence
             of each Item number to skip table-of-contents repetitions).
          4. Slice text between consecutive positions → (section_name, text).

        Returns:
            [(section_name, section_text), …] sorted by document order.
        """
        positions: List[Tuple[int, str]] = []

        for compiled_pat, section_name in COMPILED_SECTION_PATTERNS.items():
            for match in compiled_pat.finditer(full_text):
                start = match.start()
                # Find line boundaries around this match
                line_start = full_text.rfind("\n", 0, start) + 1
                line_end = full_text.find("\n", start)
                line_end = line_end if line_end != -1 else len(full_text)
                line = full_text[line_start:line_end]

                # Only accept short header-like lines
                if len(line.strip()) < self._MAX_HEADER_LINE_LEN:
                    positions.append((start, section_name))

        # Sort by position; deduplicate per Item key (e.g., "Item 7").
        # IMPORTANT: keep the LAST occurrence of each item, not the first.
        # The Table of Contents lists every item near the top of the file
        # (first occurrence).  The actual body section header appears later
        # (last occurrence).  We want body positions for correct text slicing.
        positions.sort(key=lambda x: x[0])
        seen_items: Dict[str, Tuple[int, str]] = {}
        for pos, name in positions:
            item_key = name.split(" - ")[0].strip()  # "Item 7 - MD&A" → "Item 7"
            seen_items[item_key] = (pos, name)       # overwrite → last occurrence wins
        deduped: List[Tuple[int, str]] = sorted(seen_items.values(), key=lambda x: x[0])

        if not deduped:
            logger.warning(
                "No 10-K section headers detected — "
                "treating entire document as a single section."
            )
            return [("Full Document", full_text)]

        # Guard: if ALL detected sections are crammed into the last 10% of the
        # document, they are almost certainly a cross-reference/exhibit index
        # (e.g. Intel's "Form 10-K Cross-Reference Index"), not actual body
        # section headers.  In this case the real prose comes BEFORE the index,
        # so we prepend the unsectioned body text as a "Full Document" block and
        # treat the index fragments as tiny trailing sections.
        first_section_pos = deduped[0][0]
        if first_section_pos > len(full_text) * 0.90:
            logger.warning(
                f"All section headers start at char {first_section_pos:,} "
                f"({first_section_pos / len(full_text):.0%} into document) — "
                "likely a cross-reference index, not body headers. "
                "Treating content before index as 'Full Document'."
            )
            body_text = full_text[:first_section_pos].strip()
            if len(body_text) > 100:
                return [("Full Document", body_text)]
            return [("Full Document", full_text)]

        # Slice text between consecutive boundaries
        sections: List[Tuple[str, str]] = []
        for i, (start, name) in enumerate(deduped):
            end = deduped[i + 1][0] if i + 1 < len(deduped) else len(full_text)
            section_text = full_text[start:end].strip()
            if len(section_text) > 100:  # skip trivially empty sections
                sections.append((name, section_text))

        logger.info(
            f"Detected {len(sections)} 10-K sections: "
            f"{[s[0] for s in sections]}"
        )
        return sections

    # ── Phase 2: Semantic splitting per section ────────────────────────────────

    def chunk(self, full_text: str) -> List[Tuple[str, str]]:
        """
        Apply hierarchical → semantic chunking to the full document text.

        Returns:
            List of (section_name, chunk_text) tuples, ready for embedding.
        """
        all_chunks: List[Tuple[str, str]] = []
        sections = self._split_into_sections(full_text)

        for section_name, section_text in sections:
            logger.debug(
                f"  Chunking '{section_name}' ({len(section_text):,} chars)"
            )
            try:
                # SemanticChunker respects sentence boundaries and groups
                # semantically similar sentences into the same chunk.
                docs = self._semantic.create_documents([section_text])
                for doc in docs:
                    all_chunks.append((section_name, doc.page_content))

            except Exception as exc:
                # SemanticChunker can OOM on very large sections (Item 8 in
                # particular can exceed 100 k chars).  Fall back gracefully.
                logger.warning(
                    f"SemanticChunker failed for '{section_name}': {exc}  "
                    f"→ Falling back to RecursiveCharacterTextSplitter."
                )
                docs = self._fallback.create_documents([section_text])
                for doc in docs:
                    all_chunks.append((section_name, doc.page_content))

        logger.info(
            f"Chunking complete — {len(all_chunks)} total chunks produced."
        )
        return all_chunks


# ─────────────────────────────────────────────────────────────────────────────
# 6.  Embedding Model Factory
# ─────────────────────────────────────────────────────────────────────────────


def build_embedding_model():
    """
    Instantiate and return the configured dense embedding model.

    Selection logic (controlled via config/settings.py or .env):
        USE_OPENAI_EMBEDDINGS=true  → OpenAI text-embedding-3-small
                                      (cloud-hosted, 1 536 dims, requires key)
        USE_OPENAI_EMBEDDINGS=false → BAAI/bge-large-en-v1.5 via HuggingFace
                                      (local inference, 1 024 dims, no API key)

    BGE-large rationale
    ───────────────────
    Ranked top-5 on MTEB retrieval benchmark; specifically fine-tuned for
    asymmetric retrieval (short query → long passage).  Runs on CPU (slower
    but viable for batch ingestion); switch model_kwargs["device"] to "cuda"
    for GPU-accelerated ingestion.

    OpenAI text-embedding-3-small rationale
    ────────────────────────────────────────
    Cost-effective option if GPU is unavailable.  At $0.02/1M tokens it is
    cheap to embed an entire 10-K corpus.  Requires AZURE_OPENAI_API_KEY in .env.

    Returns:
        A LangChain Embeddings-compatible object exposing embed_documents().
    """
    if USE_OPENAI_EMBEDDINGS:
        api_key = os.getenv("AZURE_OPENAI_API_KEY")
        if not api_key:
            raise EnvironmentError(
                "USE_OPENAI_EMBEDDINGS=true but AZURE_OPENAI_API_KEY is not set. "
                "Add it to your .env file."
            )
        logger.info(f"Embedding model: Azure OpenAI {AZURE_EMBED_DEPLOYMENT}")
        return AzureOpenAIEmbeddings(
            azure_deployment=AZURE_EMBED_DEPLOYMENT,
            azure_endpoint=AZURE_OPENAI_ENDPOINT,
            api_key=api_key,
            api_version=AZURE_OPENAI_API_VERSION,
            chunk_size=16,  # max texts per API call — prevents 300k token limit on large JPM sections
        )

    logger.info(f"Embedding model: HuggingFace {EMBEDDING_MODEL} (local)")
    return HuggingFaceEmbeddings(
        model_name=EMBEDDING_MODEL,
        # Change "cpu" → "cuda" to leverage NVIDIA GPU for faster ingestion
        model_kwargs={"device": "cpu"},
        encode_kwargs={
            "normalize_embeddings": True,  # L2-normalise → dot product == cosine sim
            "batch_size": 32,              # tune up for GPU, down for low-RAM CPU
        },
    )


# ─────────────────────────────────────────────────────────────────────────────
# 7.  Qdrant Vector Store Indexer
# ─────────────────────────────────────────────────────────────────────────────


class QdrantIndexer:
    """
    Manages a local Qdrant collection for dense ANN (approximate nearest
    neighbour) vector search.

    Persistence
    ───────────
    Uses QdrantClient(path=…) — file-based SQLite-backed store.
    No Docker or external service required.  The index survives process
    restarts, which is critical when ingestion and retrieval are separate
    services.

    Collection Schema
    ─────────────────
    vector dim:    EMBEDDING_DIM (1 024 for BGE-large, 1 536 for OpenAI)
    distance:      Cosine  (L2-normalised embeddings → cosine == dot product)
    payload:
        text            — chunk text (returned at query time, no extra lookup)
        company_ticker  — filterable field (e.g., must_match: "NVDA")
        fiscal_year     — filterable field (e.g., must_match: "2024")
        document_type   — always "10-K"
        section_name    — e.g. "Item 7 - MD&A"
        filing_source   — original filename
        chunk_index     — sequential position within the document
        char_count      — chunk length in characters

    HNSW Index Config
    ─────────────────
    m=16, ef_construct=200 is a standard production tradeoff:
      • Higher m → better recall, more RAM per vector
      • Higher ef_construct → better graph quality, slower build time
    indexing_threshold=20_000 avoids rebuilding HNSW during small test runs.
    """

    def __init__(self) -> None:
        Path(QDRANT_PATH).mkdir(parents=True, exist_ok=True)
        self.client = QdrantClient(path=QDRANT_PATH)
        self._ensure_collection()

    def _ensure_collection(self) -> None:
        """Create the Qdrant collection if it does not already exist."""
        existing = {c.name for c in self.client.get_collections().collections}
        if QDRANT_COLLECTION_NAME not in existing:
            self.client.create_collection(
                collection_name=QDRANT_COLLECTION_NAME,
                vectors_config=VectorParams(
                    size=EMBEDDING_DIM,
                    distance=Distance.COSINE,
                ),
                hnsw_config=HnswConfigDiff(
                    m=16,               # bidirectional links per node
                    ef_construct=200,   # construction-time beam width
                    full_scan_threshold=10_000,
                ),
                optimizers_config=OptimizersConfigDiff(
                    # Only build HNSW after 20 k vectors to avoid overhead
                    # during small initial ingestion runs.
                    indexing_threshold=20_000,
                ),
            )
            logger.info(
                f"Created Qdrant collection '{QDRANT_COLLECTION_NAME}' "
                f"dim={EMBEDDING_DIM}, distance=COSINE, path={QDRANT_PATH}"
            )
        else:
            logger.info(
                f"Using existing Qdrant collection '{QDRANT_COLLECTION_NAME}'"
            )

    def upsert_chunks(
        self, chunks: List[DocumentChunk], batch_size: int = 64
    ) -> None:
        """
        Upsert a list of embedded DocumentChunks into Qdrant.

        Uses upsert (not insert) to make ingestion idempotent — re-running
        the pipeline updates existing points rather than creating duplicates.
        Points are sent in batches to limit peak memory usage.

        Args:
            chunks:      List of DocumentChunks with .embedding set.
            batch_size:  Number of points per Qdrant upsert call.
        """
        if not chunks:
            logger.warning("QdrantIndexer.upsert_chunks: empty chunk list — skipping.")
            return

        points = [c.to_qdrant_point() for c in chunks]

        for i in range(0, len(points), batch_size):
            batch = points[i : i + batch_size]
            self.client.upsert(
                collection_name=QDRANT_COLLECTION_NAME,
                points=batch,
                wait=True,  # wait for WAL flush → guarantees durability
            )
            logger.info(
                f"Qdrant upsert: batch {i // batch_size + 1} "
                f"({len(batch)} points)"
            )

    def get_collection_info(self) -> Dict[str, Any]:
        """
        Return a snapshot of collection stats — useful for health checks
        and post-ingestion validation.

        Uses getattr with None defaults because qdrant-client ≥ 1.10 moved
        some counts to lazy-evaluated fields that may not be present on every
        SDK version.  This keeps the method forward- and backward-compatible.
        """
        info = self.client.get_collection(QDRANT_COLLECTION_NAME)
        return {
            "vectors_count": getattr(info, "vectors_count", None),
            "indexed_vectors_count": getattr(info, "indexed_vectors_count", None),
            "points_count": getattr(info, "points_count", None),
            "status": str(info.status),
        }


# ─────────────────────────────────────────────────────────────────────────────
# 8.  BM25 Sparse Index Builder
#     Ready for Phase 2 Hybrid Search (dense ⊕ sparse via RRF)
# ─────────────────────────────────────────────────────────────────────────────


class BM25IndexBuilder:
    """
    Builds and persists a BM25Okapi sparse lexical index over all ingested chunks.

    BM25 Rationale
    ──────────────
    Dense vector search excels at semantic matching but misses exact lexical
    matches.  In financial analysis, precise terms are critical:
      • "EBITDA" vs "earnings before interest"
      • Specific revenue line items ("data center revenue")
      • Numerical figures ("$26.97 billion")
    BM25 catches these exact matches that dense vectors may place far apart.

    Phase 2 Hybrid Search Plan
    ───────────────────────────
    1. Query → BM25 top-K  (lexical candidates)
    2. Query → Qdrant top-K (semantic candidates)
    3. Fuse rankings with Reciprocal Rank Fusion (RRF)
    4. Re-rank fused list with cross-encoder (ms-marco-MiniLM-L-6-v2)
    5. Top-N chunks → LLM context window

    Storage
    ───────
    data/index/bm25_index.pkl    — serialised BM25Okapi object (IDF weights,
                                    term frequencies)
    data/index/bm25_corpus.json  — {chunk_id: chunk_text} for text retrieval

    TODO (Phase 2):
        Replace the simple whitespace tokenizer with a financial-domain
        tokenizer (spaCy + financial NLP model) that handles compound
        terms ("net-revenue", "year-over-year") as single tokens.
    """

    BM25_INDEX_PATH: Path = Path(INDEX_DIR) / "bm25_index.pkl"
    BM25_CORPUS_PATH: Path = Path(INDEX_DIR) / "bm25_corpus.json"

    def __init__(self) -> None:
        Path(INDEX_DIR).mkdir(parents=True, exist_ok=True)
        self._corpus: Dict[str, str] = {}        # {chunk_id: text}
        self._tokenized: List[List[str]] = []    # tokenised corpus for BM25Okapi
        self._chunk_ids: List[str] = []          # parallel list — same order as tokenised

    # ── Tokeniser ─────────────────────────────────────────────────────────────

    @staticmethod
    def _tokenize(text: str) -> List[str]:
        """
        Minimal tokeniser: lowercase, strip non-word chars (preserve hyphens
        for compound financial terms like "year-over-year"), split on whitespace.

        TODO Phase 2: swap for spaCy + financial entity recognition.
        """
        cleaned = re.sub(r"[^\w\s\-]", " ", text.lower())
        return [tok for tok in cleaned.split() if len(tok) > 1]

    # ── Build ──────────────────────────────────────────────────────────────────

    def add_chunks(self, chunks: List[DocumentChunk]) -> None:
        """
        Add DocumentChunks to the in-memory corpus.
        Must be called before build_and_save().
        """
        for chunk in chunks:
            self._corpus[chunk.chunk_id] = chunk.text
            self._chunk_ids.append(chunk.chunk_id)
            self._tokenized.append(self._tokenize(chunk.text))

    def build_and_save(self) -> None:
        """
        Build the BM25Okapi index from the accumulated corpus and persist
        both the model and the corpus to disk.

        This is a synchronous, blocking operation — call it after all PDFs
        have been processed (not per-PDF).
        """
        if not self._tokenized:
            logger.warning("BM25IndexBuilder: corpus is empty — skipping build.")
            return

        logger.info(
            f"Building BM25 index over {len(self._tokenized):,} chunks …"
        )
        bm25 = BM25Okapi(self._tokenized)  # computes IDF weights over full corpus

        # Persist BM25 model + chunk ID list (needed to map score → chunk)
        with open(self.BM25_INDEX_PATH, "wb") as fh:
            pickle.dump({"bm25": bm25, "chunk_ids": self._chunk_ids}, fh)

        # Persist corpus as human-readable JSON (used to return chunk text at
        # query time without hitting Qdrant for the BM25 candidates)
        with open(self.BM25_CORPUS_PATH, "w", encoding="utf-8") as fh:
            json.dump(self._corpus, fh, ensure_ascii=False, indent=2)

        logger.info(
            f"BM25 index saved → {self.BM25_INDEX_PATH} "
            f"({len(self._tokenized):,} documents)"
        )

    # ── Load (Phase 2 retrieval) ───────────────────────────────────────────────

    @classmethod
    def load(
        cls,
    ) -> Tuple["BM25Okapi", List[str], Dict[str, str]]:
        """
        Load a previously built BM25 index from disk.

        Returns:
            bm25_model:  BM25Okapi object — call bm25_model.get_scores(tokens)
            chunk_ids:   Ordered list of chunk UUIDs (index → chunk_id)
            corpus:      {chunk_id: chunk_text} for text retrieval

        Usage in Phase 2:
            bm25, ids, corpus = BM25IndexBuilder.load()
            query_tokens = BM25IndexBuilder._tokenize("data center revenue growth")
            scores = bm25.get_scores(query_tokens)
            top_k = [ids[i] for i in scores.argsort()[-10:][::-1]]
            results = [corpus[cid] for cid in top_k]

        Raises:
            FileNotFoundError: Index has not been built yet.
        """
        inst = cls()
        if not inst.BM25_INDEX_PATH.exists():
            raise FileNotFoundError(
                f"BM25 index not found at '{inst.BM25_INDEX_PATH}'. "
                "Run ingestion first to build the index."
            )

        with open(inst.BM25_INDEX_PATH, "rb") as fh:
            data = pickle.load(fh)

        with open(inst.BM25_CORPUS_PATH, "r", encoding="utf-8") as fh:
            corpus = json.load(fh)

        logger.info(
            f"Loaded BM25 index — {len(data['chunk_ids']):,} documents"
        )
        return data["bm25"], data["chunk_ids"], corpus


# ─────────────────────────────────────────────────────────────────────────────
# 9.  Ingestion Pipeline — Async Orchestrator
# ─────────────────────────────────────────────────────────────────────────────


class IngestionPipeline:
    """
    Async orchestrator that drives the full Phase-1 ingestion pipeline.

    Concurrency Model
    ─────────────────
    asyncio event loop
        └── asyncio.Semaphore(MAX_CONCURRENT_PDFS)   ← back-pressure
            └── loop.run_in_executor(ThreadPoolExecutor)
                ├── PDFParser.parse()         CPU / IO-bound
                ├── HierarchicalSemanticChunker.chunk()  CPU-bound
                └── embed_documents()         CPU / GPU-bound

    Heavy compute work runs in a thread pool so the event loop stays
    responsive.  The Semaphore limits simultaneous PDF processing to
    prevent OOM when embedding large filings in parallel.

    Qdrant upsert and BM25 accumulation are I/O-light and run on the
    main thread after all async tasks complete.

    Idempotency
    ───────────
    Qdrant upsert is idempotent (chunk_id UUIDs are deterministically
    derived from chunk content via uuid5 in production; here uuid4 is
    used for simplicity — re-ingestion appends new points).
    TODO: switch to uuid5(NAMESPACE_URL, ticker+year+section+chunk_index)
    for true idempotent re-ingestion.
    """

    def __init__(self) -> None:
        logger.info("═" * 60)
        logger.info("Initialising IngestionPipeline")
        logger.info("═" * 60)

        self.parser = PDFParser()
        self.html_parser = HTMLParser()
        self.metadata_extractor = MetadataExtractor()

        # Embedding model is loaded once here (heavy: ~1-3 GB model weights)
        self.embedding_model = build_embedding_model()

        # Chunker receives the embedding model reference (SemanticChunker uses
        # it for breakpoint detection — no extra model load)
        self.chunker = HierarchicalSemanticChunker(self.embedding_model)

        # Vector DB and sparse index
        self.qdrant_indexer = QdrantIndexer()
        self.bm25_builder = BM25IndexBuilder()

        # Thread pool for offloading blocking/CPU-bound work
        self._executor = ThreadPoolExecutor(max_workers=MAX_CONCURRENT_PDFS)

        # Semaphore limits simultaneous PDF processing
        self._semaphore = asyncio.Semaphore(MAX_CONCURRENT_PDFS)

        # Ensure output directories exist
        PROCESSED_DATA_DIR.mkdir(parents=True, exist_ok=True)

        logger.info("IngestionPipeline ready.")

    # ── Synchronous per-PDF processing (runs in thread pool) ─────────────────

    def _process_file_sync(self, file_path: Path) -> List[DocumentChunk]:
        """
        Blocking, single-threaded processing of one PDF or HTML file.

        Routes to the correct parser based on file extension:
          • .pdf  → PDFParser  (pdfplumber)
          • .htm / .html → HTMLParser  (BeautifulSoup + lxml)

        Steps are identical after parsing:
            1. Parse → full_text
            2. Extract metadata → ticker, fiscal_year
            3. Hierarchical + semantic chunking → (section, text) pairs
            4. Build DocumentChunk objects with full metadata
            5. Generate dense embeddings (batched)
            6. Persist chunks as JSON to data/processed/

        Args:
            file_path: Path to the PDF or HTML filing.

        Returns:
            List of embedded DocumentChunks.
        """
        suffix = file_path.suffix.lower()
        if suffix in (".htm", ".html"):
            parser_fn = self.html_parser.parse
        else:
            parser_fn = self.parser.parse

        logger.info(f"[SYNC] ▶ {file_path.name}")

        # Step 1: Parse
        full_text, page_texts = parser_fn(file_path)

        # Step 2: Metadata
        base_meta = self.metadata_extractor.extract(
            file_path, doc_text=full_text[:5_000]
        )
        logger.info(
            f"[{file_path.name}] "
            f"ticker={base_meta['company_ticker']}, "
            f"year={base_meta['fiscal_year']}"
        )

        # Step 3: Chunking
        chunk_tuples = self.chunker.chunk(full_text)  # [(section_name, text), …]

        # Step 4: Build DocumentChunk objects
        chunks: List[DocumentChunk] = []
        for idx, (section_name, chunk_text) in enumerate(chunk_tuples):
            if len(chunk_text.strip()) < 50:
                continue
            chunks.append(
                DocumentChunk(
                    chunk_id=str(
                        uuid.uuid5(
                            uuid.NAMESPACE_URL,
                            f"{file_path.stem}::{idx}::{chunk_text[:120]}",
                        )
                    ),
                    text=chunk_text,
                    metadata={
                        **base_meta,
                        "section_name": section_name,
                        "chunk_index": idx,
                        "char_count": len(chunk_text),
                    },
                )
            )

        if not chunks:
            logger.warning(f"[{file_path.name}] No usable chunks — skipping embedding.")
            return []

        # Step 5: Embed
        logger.info(f"[{file_path.name}] Embedding {len(chunks)} chunks …")
        texts = [c.text for c in chunks]
        embeddings = self.embedding_model.embed_documents(texts)
        for chunk, emb in zip(chunks, embeddings):
            chunk.embedding = emb

        # Step 6: Persist processed chunks
        out_path = PROCESSED_DATA_DIR / f"{file_path.stem}_chunks.json"
        with open(out_path, "w", encoding="utf-8") as fh:
            json.dump(
                [{"chunk_id": c.chunk_id, "metadata": c.metadata, "text": c.text}
                 for c in chunks],
                fh, indent=2, ensure_ascii=False,
            )
        logger.info(f"[{file_path.name}] Persisted {len(chunks)} chunks → {out_path}")
        return chunks

    def _process_pdf_sync(self, pdf_path: Path) -> List[DocumentChunk]:
        """Backward-compatible alias — delegates to _process_file_sync."""
        return self._process_file_sync(pdf_path)

    # ── Async wrapper ─────────────────────────────────────────────────────────

    async def _process_file_async(self, file_path: Path) -> List[DocumentChunk]:
        """
        Async wrapper: offloads _process_file_sync to the thread pool.

        The Semaphore ensures at most MAX_CONCURRENT_PDFS files are in-flight
        simultaneously, preventing OOM on machines with limited RAM.
        """
        async with self._semaphore:
            loop = asyncio.get_event_loop()
            try:
                return await loop.run_in_executor(
                    self._executor, self._process_file_sync, file_path
                )
            except (FileNotFoundError, ValueError) as exc:
                logger.error(f"Skipping '{file_path.name}': {exc}")
                return []
            except Exception as exc:
                logger.exception(f"Unexpected error processing '{file_path.name}': {exc}")
                return []

    async def _process_pdf_async(self, pdf_path: Path) -> List[DocumentChunk]:
        """Backward-compatible alias — delegates to _process_file_async."""
        return await self._process_file_async(pdf_path)

    # ── Main entry point ──────────────────────────────────────────────────────

    async def run(
        self,
        pdf_dir: Optional[Path] = None,
        htm_dir: Optional[Path] = None,
    ) -> Dict[str, Any]:
        """
        Discover all PDFs and/or HTML filings and run the full ingestion pipeline.

        Processing flow:
            1. Glob *.pdf from pdf_dir  (defaults to RAW_DATA_DIR).
            2. Glob *.htm / *.html from htm_dir  (if provided).
            2. Launch all PDFs concurrently (bounded by Semaphore).
            3. Collect all DocumentChunks.
            4. Upsert into Qdrant.
            5. Build + save BM25 index.
            6. Return summary stats.

        Args:
            pdf_dir:  Directory to scan for PDFs.  Defaults to RAW_DATA_DIR.
            htm_dir:  Directory to scan for HTML filings (.htm / .html).
                      When provided, HTML files are processed alongside PDFs.

        Returns:
            Summary dict with files_found, files_processed, total_chunks, etc.
        """
        all_file_paths: List[Path] = []

        # ── Discover PDFs ──────────────────────────────────────────────────────
        # Only scan PDFs when:
        #   • pdf_dir is explicitly provided, OR
        #   • no htm_dir is provided (backward-compatible default behaviour)
        # When htm_dir is set and pdf_dir is not, skip PDFs entirely so that
        # running with HTML_DATA_DIR doesn't double-ingest from the PDF folder.
        if pdf_dir is not None or htm_dir is None:
            target_dir = pdf_dir or RAW_DATA_DIR
            pdf_paths = sorted(Path(target_dir).glob("*.pdf"))
            all_file_paths.extend(pdf_paths)
            if pdf_paths:
                logger.info(f"Found {len(pdf_paths)} PDF(s) in '{target_dir}'")

        # ── Discover HTML filings ──────────────────────────────────────────────
        if htm_dir is not None:
            htm_paths = sorted(
                list(Path(htm_dir).glob("*.htm")) + list(Path(htm_dir).glob("*.html"))
            )
            all_file_paths.extend(htm_paths)
            if htm_paths:
                logger.info(f"Found {len(htm_paths)} HTML filing(s) in '{htm_dir}'")

        if not all_file_paths:
            logger.warning("No input files found (checked PDF dir and HTML dir).")
            return {"files_found": 0, "files_processed": 0, "total_chunks": 0}

        logger.info(
            f"Total files to ingest: {len(all_file_paths)} — starting async pipeline …"
        )

        # Launch all file processing tasks concurrently
        tasks = [self._process_file_async(p) for p in all_file_paths]
        results: List[List[DocumentChunk]] = await asyncio.gather(*tasks)

        # Flatten and count
        all_chunks: List[DocumentChunk] = []
        files_processed = 0
        for chunk_list in results:
            if chunk_list:
                all_chunks.extend(chunk_list)
                files_processed += 1

        if not all_chunks:
            logger.error("No chunks produced — check file paths and parsing logs.")
            return {
                "files_found": len(all_file_paths),
                "files_processed": 0,
                "total_chunks": 0,
            }

        logger.info(
            f"All files processed. "
            f"Total chunks: {len(all_chunks):,} from {files_processed} file(s)."
        )

        # ── Upsert into Qdrant (dense vector search) ──────────────────────────
        self.qdrant_indexer.upsert_chunks(all_chunks)
        collection_stats = self.qdrant_indexer.get_collection_info()
        logger.info(f"Qdrant stats: {collection_stats}")

        # ── Build BM25 index (sparse/lexical search) ──────────────────────────
        self.bm25_builder.add_chunks(all_chunks)
        self.bm25_builder.build_and_save()

        summary = {
            "files_found": len(all_file_paths),
            "files_processed": files_processed,
            "total_chunks": len(all_chunks),
            "qdrant_collection": QDRANT_COLLECTION_NAME,
            "bm25_index_path": str(BM25IndexBuilder.BM25_INDEX_PATH),
            "qdrant_vectors_count": collection_stats.get("vectors_count"),
        }
        logger.info(f"Ingestion complete — summary: {summary}")
        return summary


# ─────────────────────────────────────────────────────────────────────────────
# 10.  CLI Entry Point
# ─────────────────────────────────────────────────────────────────────────────


async def main() -> None:
    """
    Run the ingestion pipeline from the command line.

        python src/ingestion.py
    or with HTML filings:
        HTML_DATA_DIR=/path/to/html python src/ingestion.py

    Reads PDFs from RAW_DATA_DIR and (optionally) HTML filings from
    HTML_DATA_DIR — both configured in config/settings.py or environment.
    """
    import os
    htm_dir_env = os.getenv("HTML_DATA_DIR", "").strip()
    htm_dir = Path(htm_dir_env) if htm_dir_env else None

    pipeline = IngestionPipeline()
    summary = await pipeline.run(htm_dir=htm_dir)

    print()
    print("=" * 60)
    print("  INGESTION SUMMARY")
    print("=" * 60)
    for key, value in summary.items():
        print(f"  {key:<28} {value}")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(main())
