---
title: Financial Intelligence RAG
emoji: 📈
colorFrom: blue
colorTo: green
sdk: gradio
sdk_version: 4.44.1
app_file: app.py
pinned: false
short_description: Evaluation-driven SEC 10-K RAG (Voyage, Qdrant, Mistral)
---

# Financial Intelligence RAG

Evaluation-driven retrieval-augmented generation over multi-year SEC Form 10-K filings.

## Overview

Analysts asking questions across several fiscal years of 10-Ks face a retrieval problem, not just a language-model problem: the same metrics appear in multiple filings, comparative tables mix periods in one passage, and answers must stay tied to the correct company and year.

This project is a **Financial RAG** system built to surface the right evidence first, then generate an answer only from that evidence. Design and iteration are guided by a fixed **50-query golden evaluation suite**, with a versioned baseline for regression comparison—not by demos alone.

## Architecture

```
User
  → Gradio UI (Hugging Face Spaces)  /  optional local Chainlit
  → Query
  → Dense retrieval (Voyage embeddings → Qdrant Cloud)
  → Reranking (Voyage)
  → Context assembly
  → Mistral generation
  → Answer + sources
```

Orchestration for the demo path is a thin `RAGPipeline` (`src/pipeline.py`): it calls the existing retriever, then the grounded generator. There is no agent graph in the public UI path.

| Component | Role in the deployed stack |
|---|---|
| **Gradio** (`app.py`) | Free Hugging Face Spaces UI over `RAGPipeline` |
| **Chainlit** (`chainlit_app.py`) | Optional local chat UI (same pipeline) |
| **Voyage** (`voyage-finance-2`) | Query/document embeddings |
| **Qdrant Cloud** | Vector store for chunk embeddings + metadata filters |
| **Voyage** (`rerank-2.5`) | Cross-encoder-style reranking of candidates |
| **Mistral** (`ministral-14b-latest`) | Grounded answer generation |

## Data

Indexed corpus (semantic chunks from SEC 10-K HTML filings):

| Company | Ticker | Fiscal / calendar years present |
|---|---|---|
| Boeing | BA | 2023, 2024, 2025 |
| Intel | INTC | 2023, 2024, 2025 |
| JPMorgan Chase | JPM | 2023, 2024, 2025 |
| NVIDIA | NVDA | 2023, 2024, 2025, 2026 |

**13 filings**, on the order of **~1.8k chunks** in the Voyage / Qdrant Cloud collection used by the demo (`sec_10k_filings_voyage_finance_2`). Chunk metadata includes ticker, fiscal year, filing source, section name, and document type where available.

This is a focused multi-year, multi-issuer corpus—not a market-wide filing archive.

## Retrieval Pipeline

Implemented in `src/retrieval.py` (`HybridRetriever`), configured for the cloud demo as **dense-only** (`RETRIEVAL_MODE=dense`):

1. **Embeddings** — Voyage Finance (`voyage-finance-2`) embeds the query; the same model family was used to index chunks in Qdrant.
2. **Qdrant Cloud** — Approximate nearest-neighbor search over the collection, with optional metadata filters (e.g. `company_ticker`).
3. **Retrieval** — Top-`k` dense hits (default 20) are returned with payload text and metadata.
4. **Reranking** — Voyage `rerank-2.5` rescores a shortlist (default top 10) for the query.
5. **Metadata** — Filings are identifiable via fields such as `filing_source`, `fiscal_year`, `section_name`, and `company_ticker` (no invented page numbers).
6. **Context construction** — Reranked chunks are formatted as numbered `[Source N]` blocks for the generator (`src/generation.py`).

The codebase also supports local hybrid BM25 + dense fusion for experimentation; the **evaluated / deployed cloud baseline uses dense + Voyage rerank against Qdrant Cloud**.

## Generation

Implemented in `src/generation.py` (`AnswerGenerator`):

- **Model:** Mistral via API (`ministral-14b-latest` by default; `LLM_PROVIDER=mistral`).
- **Grounding:** The model is instructed to answer **only** from supplied passages.
- **Numbers:** Prefer figures as stated in evidence; avoid unsupported calculations.
- **Insufficient evidence:** If passages cannot support the question, the system states that explicitly and does not invent citations.
- **Attribution:** Inline `[Source N]` citations mapped back to real chunk metadata (filing, year, section when present).

Structured outputs (`GenerationResult` / `PipelineResult`) expose answer, sources, sufficiency flags, and latency for UI and e2e eval.

## Evaluation

Two complementary paths are kept distinct:

| Path | Entry point | What it measures |
|---|---|---|
| **Retrieval / evidence baseline** | `scripts/golden_eval.py` (agent path with relevance grading) | Source coverage after grading + numeric token overlap vs golden answers |
| **Generation / e2e** | `scripts/e2e_eval.py` (`RAGPipeline`) | Same source/numeric helpers on reranked chunks + generation; latency; citation validity — **does not overwrite** the canonical baseline |

### Canonical baseline (50-query golden suite)

Dataset: `data/rag-golden-queries-v3.md`  
Artifacts: `results/baseline.json`, `results/baseline.md`  
Stack: Mistral + Qdrant Cloud + Voyage embeddings/reranking + dense retrieval  
Date: 2026-09-22

| Metric | Value |
|---|---:|
| Avg source recall | **0.867** |
| Avg source precision | **0.660** |
| Avg numeric recall | **0.723** |
| Strict passes | **34/50 (68%)** |

**How to read these:** source recall/precision reflect whether expected *filings* appear in the graded evidence set; numeric recall is overlap of numeric tokens between the golden answer and the generated answer; a strict pass requires full source recall, numeric recall ≥ 0.5, and no fallback. **68% is the strict-pass rate on this suite—not “overall RAG accuracy.”**

## Example Questions

From the golden suite and demo smoke cases:

1. **Factual lookup** — What business segments does NVIDIA report in its fiscal 2024 Form 10-K?
2. **Numerical lookup** — What was Boeing's total consolidated revenue and GAAP net loss attributable to shareholders in 2023?
3. **Cross-year comparison** — How did NVIDIA's Data Center revenue change from fiscal 2023 to fiscal 2024?
4. **Multi-source / cross-company** — Compare Boeing's 2023 commercial airplanes revenue with NVIDIA's fiscal 2024 Data Center revenue.
5. **Insufficient evidence** — What was JPMorgan's total assets as of December 31, 2099?

## Deployment

### Hugging Face Spaces (free Gradio SDK)

Docker Spaces are paid on current HF plans; this demo targets a **free Gradio** Space.

1. Create (or reuse) a Space with **SDK = Gradio**, hardware **CPU basic**.
2. Push this repo to the Space (see steps below). Gradio entrypoint: **`app.py`**.
3. In **Settings → Variables and secrets**, set:

| Secret | Purpose |
|---|---|
| `QDRANT_URL` | Qdrant Cloud URL |
| `QDRANT_API_KEY` | Qdrant Cloud key |
| `VOYAGE_API_KEY` | Voyage embeddings + rerank |
| `MISTRAL_AI_STUDIO_KEY` | Mistral generation (alias: `MISTRAL_API_KEY`) |

4. Prefer installing the lean cloud deps on the Space. Either:
   - push with `requirements-space.txt` copied to `requirements.txt` on the Space remote, **or**
   - keep both files and ensure the Space build uses the space file (HF Gradio installs `requirements.txt` by default).

**Push example** (from this repo, after `hf auth login` / SSH to `hf.co`):

```bash
git remote add hf git@hf.co:spaces/abhiramyeluri/Intelligent-Finance-rag
# One-time: make the Space install the lean dependency set
cp requirements-space.txt requirements.txt
git add requirements.txt README.md app.py
git commit -m "chore: point Space at Gradio lean requirements"
git push hf feat/deploy-rag-demo:main
# restore full local requirements from git if you need them again:
# git checkout HEAD~1 -- requirements.txt
```

Safer pattern: clone the Space separately, copy `app.py`, `src/`, `config/`, `requirements-space.txt` (as `requirements.txt`), `README.md`, and `.chainlit/` is optional for Gradio.

All model/vector calls in the deployed demo are remote APIs; no local GPU weights are required.

### Local UI

```bash
# Gradio (same as Spaces)
PYTHONPATH=. python app.py

# Optional Chainlit
PYTHONPATH=. chainlit run chainlit_app.py --host 127.0.0.1 --port 8000
```

## Engineering Decisions

| Choice | Rationale |
|---|---|
| **Qdrant Cloud** | Managed vector search with payload filters; keeps the Space free of a local vector DB |
| **Voyage** | Finance-oriented embeddings + API reranker without hosting embedding/rerank models on the Space |
| **Mistral** | Capable grounded generation via API at controllable cost for a portfolio demo |
| **Gradio** | Free Hugging Face Spaces SDK; thin UI over the same `RAGPipeline` |
| **Chainlit** | Optional richer local chat UI; not used on the free Gradio Space |

## Limitations

- **Corpus size** — Four issuers and 13 filings; not representative of all sectors or filing types.
- **Evaluation coverage** — Baseline is 50 curated queries; strong for regression, not a universal financial-QA benchmark.
- **Retrieval precision** — Average source precision **0.660** on the baseline: relevant filings are often found, but extra filings are frequently retrieved as well.
- **Numerical reasoning** — Numeric recall (**0.723**) is token overlap with golden answers, not audited accounting correctness; multi-hop arithmetic remains brittle.
- **External APIs** — Latency, rate limits, and availability depend on Voyage, Qdrant Cloud, and Mistral.
- **UI path vs baseline path** — The demo uses `RAGPipeline` (no LLM grader); the frozen baseline uses the graded agent path. Source metrics are related but not identical across paths.

## Future Work

Possible next steps (not implemented today):

- Stronger hybrid (sparse + dense) retrieval in the cloud deployment
- Table-aware chunking / retrieval for financial statements
- Broader multi-company, multi-year corpus
- Graph- or structure-augmented retrieval if the corpus justifies it
- Richer generation evaluation beyond numeric token overlap

## Local development

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt          # full local/dev stack
# pip install -r requirements-space.txt  # lean Gradio + cloud APIs only

cp .env.example .env   # fill secrets — never commit .env

PYTHONPATH=. python app.py               # Gradio on :7860
PYTHONPATH=. chainlit run chainlit_app.py --host 127.0.0.1 --port 8000
PYTHONPATH=. python scripts/ask.py "What was Boeing revenue in 2023?"
```
