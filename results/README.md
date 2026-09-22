# Evaluation Results

This folder holds golden-eval outputs from `scripts/golden_eval.py`.

## Canonical baseline (versioned)

| File | Description |
|---|---|
| `baseline.md` | Human-readable report for the 50-query suite |
| `baseline.json` | Machine-readable results for regression diffs |

**Stack:** Mistral (`ministral-14b-latest`) + Qdrant Cloud + Voyage embeddings/reranking + dense retrieval  
**Dataset:** `data/rag-golden-queries-v3.md` (50 queries)  
**Run date:** 2026-09-22

| Metric | Result |
|---|---:|
| Avg source recall | 0.867 |
| Avg source precision | 0.660 |
| Avg numeric recall | 0.723 |
| Strict passes | 34/50 (68%) |

## Local runs

All other eval artifacts (`golden_eval_*`, `*_progress.json`) are gitignored. Re-run with:

```bash
GOLDEN_EVAL_QUERY_DELAY_SECONDS=60 PYTHONPATH=. .venv/bin/python scripts/golden_eval.py
```

Use `GOLDEN_EVAL_QUERY_DELAY_SECONDS=60` to avoid Mistral rate limits.
