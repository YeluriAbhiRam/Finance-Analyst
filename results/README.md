# Evaluation Results

This folder holds evaluation outputs. There are **two distinct evaluation
paths**. Do not confuse them.

---

## 1. Canonical baseline — retrieval / evidence (versioned)

| File | Description |
|---|---|
| `baseline.md` | Human-readable report for the 50-query suite |
| `baseline.json` | Machine-readable results for regression diffs |

**How it is produced:** `scripts/golden_eval.py` → agent path  
(`run_agent`: retrieve → grade → generate)

**Stack:** Mistral (`ministral-14b-latest`) + Qdrant Cloud + Voyage embeddings/reranking + dense retrieval  
**Dataset:** `data/rag-golden-queries-v3.md` (50 queries)  
**Run date:** 2026-09-22

| Metric | Result | Layer |
|---|---:|---|
| Avg source recall | 0.867 | Retrieval / evidence (post-grader filings) |
| Avg source precision | 0.660 | Retrieval / evidence |
| Avg numeric recall | 0.723 | Generation overlap vs golden answer |
| Strict passes | 34/50 (68%) | Combined evidence gate |

These files are the **frozen portfolio baseline**. Do not overwrite them when
iterating on the new `RAGPipeline` generation path.

Re-run the agent-path evaluator (writes a *new* dated artifact; does not
replace baseline unless you copy files manually):

```bash
GOLDEN_EVAL_QUERY_DELAY_SECONDS=60 PYTHONPATH=. .venv/bin/python scripts/golden_eval.py
```

---

## 2. Generation / e2e evaluation — pipeline path (local, gitignored)

**How it is produced:** `scripts/e2e_eval.py` → `RAGPipeline`  
(`query → retrieve → rerank → generate`)

Artifacts are named `e2e_eval_*` and are **not** the canonical baseline.

| Concern | What is measured |
|---|---|
| **Retrieval metrics** | Source recall / precision on *reranked* pipeline chunks (no LLM grader) |
| **Generation / e2e metrics** | Existing numeric-token overlap vs golden answer; evidence-sufficient rate; citation validity; latency |

```bash
# Representative subset
PYTHONPATH=. .venv/bin/python scripts/e2e_eval.py --limit 5

# Full suite (pace for Mistral rate limits)
E2E_EVAL_QUERY_DELAY_SECONDS=60 PYTHONPATH=. .venv/bin/python scripts/e2e_eval.py

# Selected ids
PYTHONPATH=. .venv/bin/python scripts/e2e_eval.py --ids 1,8,16,40,50
```

### Why two paths?

| | Baseline (`golden_eval.py`) | E2E (`e2e_eval.py`) |
|---|---|---|
| Orchestration | Agent + relevance grader | Thin `RAGPipeline` (UI/backend path) |
| Source metrics | After grader filtering | After rerank, before generation |
| Writes `baseline.*`? | Only if you manually promote a run | **Never** |
| Primary use | Frozen evidence/retrieval baseline | Generation + latency iteration |

Source metrics from the two paths are **related but not identical** because the
agent grader can drop or keep chunks before sources are scored.

---

## Local runs

All non-baseline eval artifacts (`golden_eval_*`, `e2e_eval_*`, `*_progress.json`)
are gitignored. Only `baseline.md`, `baseline.json`, and this README are versioned.
