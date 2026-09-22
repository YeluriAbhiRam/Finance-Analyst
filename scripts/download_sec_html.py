"""
scripts/download_sec_html.py
============================
Downloads SEC 10-K filings as raw HTML (.htm) from EDGAR for the four
companies in this project: INTC, NVDA, BA, JPM.

Why raw HTML instead of PDF?
─────────────────────────────
10-K filings are natively authored and filed as HTML documents.  When the
SEC's interactive viewer renders them and you "print to PDF", the result is a
browser-printed file whose text layout coordinates confuse pdfplumber — you
get table-of-contents indexes and signatures pages instead of financial prose.
Parsing the native .htm eliminates this entirely.

Usage:
    python scripts/download_sec_html.py
    python scripts/download_sec_html.py --tickers INTC           # one company
    python scripts/download_sec_html.py --tickers INTC NVDA      # subset

SEC fair-use policy:
    The SEC requires a descriptive User-Agent header and limits requests to
    10 per second.  This script sleeps 0.12 s between every request.
    Ref: https://www.sec.gov/os/accessing-edgar-data
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import requests

# ── Configuration ─────────────────────────────────────────────────────────────

OUT_DIR = Path("/Users/abhiram/Desktop/Data Storage Folders/Annual Reports HTML")

# SEC requires a descriptive User-Agent — replace with your info if needed.
USER_AGENT = "FinanceAnalystRAG research@example.com"
SEC_BASE = "https://data.sec.gov"
EDGAR_BASE = "https://www.sec.gov"

# One request per ~0.12 s to stay comfortably under the SEC's 10-req/s cap.
RATE_SLEEP = 0.12

# Company metadata: ticker → (CIK, [fiscal_year_labels])
# fiscal_year_label is the year string used in local filenames (e.g. "2024")
# and maps to 10-K filings whose fiscal period ends in that calendar year.
COMPANIES: Dict[str, Tuple[str, List[str]]] = {
    "INTC": ("0000050863", ["2023", "2024", "2025"]),
    "NVDA": ("0001045810", ["2023", "2024", "2025", "2026"]),
    "BA":   ("0000012927", ["2023", "2024", "2025"]),
    "JPM":  ("0000019617", ["2023", "2024", "2025"]),
}


# ── Helpers ───────────────────────────────────────────────────────────────────

def _get(url: str) -> bytes:
    """GET with User-Agent header and rate limiting."""
    time.sleep(RATE_SLEEP)
    resp = requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=30)
    resp.raise_for_status()
    return resp.content


def _get_json(url: str) -> dict:
    return json.loads(_get(url).decode("utf-8"))


def _get_filings_for_company(cik: str) -> List[dict]:
    """
    Return all 10-K filings from the EDGAR submissions API for a given CIK.
    Each dict has keys: accessionNumber, filingDate, reportDate, primaryDocument.
    """
    url = f"{SEC_BASE}/submissions/CIK{cik}.json"
    data = _get_json(url)

    filings = data.get("filings", {}).get("recent", {})
    forms = filings.get("form", [])
    accessions = filings.get("accessionNumber", [])
    dates = filings.get("filingDate", [])
    report_dates = filings.get("reportDate", [])
    primary_docs = filings.get("primaryDocument", [])

    results = []
    for form, acc, date, rdate, pdoc in zip(
        forms, accessions, dates, report_dates, primary_docs
    ):
        if form == "10-K":
            results.append(
                {
                    "accessionNumber": acc,
                    "filingDate": date,
                    "reportDate": rdate,
                    "primaryDocument": pdoc,
                }
            )

    # Iterate ALL older archive pages — large filers like JPM have 60+ pages
    for older_file in data.get("filings", {}).get("files", []):
        if not older_file.get("name", "").startswith("CIK"):
            continue
        older_url = f"{SEC_BASE}/submissions/{older_file['name']}"
        older_data = _get_json(older_url)
        o_forms = older_data.get("form", [])
        o_accessions = older_data.get("accessionNumber", [])
        o_dates = older_data.get("filingDate", [])
        o_rdates = older_data.get("reportDate", [])
        o_pdocs = older_data.get("primaryDocument", [])
        for form, acc, date, rdate, pdoc in zip(
            o_forms, o_accessions, o_dates, o_rdates, o_pdocs
        ):
            if form == "10-K":
                results.append(
                    {
                        "accessionNumber": acc,
                        "filingDate": date,
                        "reportDate": rdate,
                        "primaryDocument": pdoc,
                    }
                )

    return results


def _fiscal_year_label(report_date: str) -> str:
    """
    Map a fiscal period end date (YYYY-MM-DD) to a fiscal year label.
    e.g. "2024-12-28" → "2024",  "2026-01-26" → "2026"
    """
    year = int(report_date[:4])
    month = int(report_date[5:7])
    # If the fiscal year ends in Jan (NVIDIA), we treat it as belonging to
    # the year that started 11 months earlier — so Jan 2026 → FY2026.
    # For all other months, the calendar year matches.
    return str(year)


def _find_best_htm_document(cik: str, accession: str) -> Optional[str]:
    """
    Look at the filing index and return the filename of the best candidate
    for the primary 10-K HTML document.

    Priority:
      1. The primaryDocument field from the submissions API (if it ends .htm/.html)
      2. The largest .htm file in the index (usually the full 10-K text)
    """
    acc_clean = accession.replace("-", "")
    index_url = (
        f"{EDGAR_BASE}/Archives/edgar/data/{int(cik)}/{acc_clean}/{accession}-index.json"
    )
    try:
        index_data = _get_json(index_url)
    except requests.HTTPError:
        return None

    files = index_data.get("documents", [])
    # Filter to .htm / .html files, skip exhibits (type != "10-K" and type != "")
    candidates = [
        f
        for f in files
        if f.get("name", "").lower().endswith((".htm", ".html"))
        and f.get("type", "") in ("10-K", "10-K/A", "")
    ]

    if not candidates:
        # Broaden: any .htm file
        candidates = [
            f
            for f in files
            if f.get("name", "").lower().endswith((".htm", ".html"))
        ]

    if not candidates:
        return None

    # Sort by size descending — the largest .htm is almost always the full 10-K text
    candidates.sort(key=lambda x: int(x.get("size", 0) or 0), reverse=True)
    return candidates[0]["name"]


def download_company(ticker: str, cik: str, target_years: List[str]) -> None:
    """Download all target-year 10-K HTML filings for one company."""
    print(f"\n{'─'*60}")
    print(f"  {ticker}  (CIK {cik})")
    print(f"{'─'*60}")

    filings = _get_filings_for_company(cik)
    print(f"  Found {len(filings)} 10-K filing(s) in EDGAR history")

    for filing in filings:
        label = _fiscal_year_label(filing["reportDate"])
        if label not in target_years:
            continue

        out_path = OUT_DIR / f"{ticker.lower()}-{label}.htm"
        if out_path.exists():
            print(f"  [SKIP]  {out_path.name} already exists ({out_path.stat().st_size:,} bytes)")
            continue

        print(f"  [GET ]  {ticker}-{label}  (filed {filing['filingDate']}, period {filing['reportDate']})")

        acc = filing["accessionNumber"]
        primary = filing["primaryDocument"]

        # Use primary doc from submissions API if it's HTML
        if primary.lower().endswith((".htm", ".html")):
            htm_name = primary
        else:
            htm_name = _find_best_htm_document(cik, acc)

        if not htm_name:
            print(f"  [WARN]  Could not locate .htm document for {ticker}-{label}")
            continue

        acc_clean = acc.replace("-", "")
        doc_url = f"{EDGAR_BASE}/Archives/edgar/data/{int(cik)}/{acc_clean}/{htm_name}"

        try:
            raw = _get(doc_url)
        except (requests.HTTPError, requests.RequestException) as exc:
            print(f"  [ERR ]  Download failed: {exc}")
            continue

        out_path.write_bytes(raw)
        print(f"  [DONE]  {out_path.name}  ({len(raw)/1_000_000:.1f} MB)")


# ── CLI ───────────────────────────────────────────────────────────────────────

def main() -> None:
    parser = argparse.ArgumentParser(description="Download SEC 10-K HTML filings")
    parser.add_argument(
        "--tickers",
        nargs="*",
        default=list(COMPANIES.keys()),
        help="Tickers to download (default: all four companies)",
    )
    args = parser.parse_args()

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    print(f"Output directory: {OUT_DIR}")

    requested = [t.upper() for t in args.tickers]
    unknown = [t for t in requested if t not in COMPANIES]
    if unknown:
        print(f"Unknown tickers: {unknown}")
        sys.exit(1)

    for ticker in requested:
        cik, years = COMPANIES[ticker]
        download_company(ticker, cik, years)

    print(f"\n{'='*60}")
    print("  Download complete.")
    htm_files = sorted(OUT_DIR.glob("*.htm"))
    print(f"  Files in {OUT_DIR.name}/:")
    for f in htm_files:
        print(f"    {f.name}  ({f.stat().st_size/1_000_000:.1f} MB)")
    print(f"{'='*60}")


if __name__ == "__main__":
    main()
