# Golden RAG v3 (50 Queries) vs. 15-Query Evaluation

**v3 run date:** 2026-09-09  
**v3 dataset:** `rag-golden-queries-v3.md`  
**v3 validity:** Valid — 50/50 queries completed with 0 evaluation errors.

## Verdict

**The aggregate statistics did not remain the same when the suite increased to 50 queries.** The larger suite produced substantially higher source recall and strict-pass rate, slightly higher numeric recall, and lower source precision.

The exact-query overlap provides a more controlled stability check: only 12 queries are text-identical across the two datasets. On those queries, source recall was identical, while source precision and numeric recall declined modestly and one strict pass regressed. This indicates that most of the full-suite change is caused by sample composition, with a smaller amount of run-to-run nondeterminism.

## Aggregate Comparison

| Metric | Current 15-query run | Official 15-query baseline | v3 50-query run | v3 vs. current | v3 vs. baseline |
|---|---:|---:|---:|---:|---:|
| Average source recall | 0.622 | 0.656 | **0.767** | **+0.145** | **+0.111** |
| Average source precision | 0.700 | 0.744 | **0.630** | **-0.070** | **-0.114** |
| Average numeric recall | 0.583 | 0.557 | **0.611** | **+0.028** | **+0.054** |
| Strict passes | 5/15 | 5/15 | **28/50** | — | — |
| Strict pass rate | 0.333 | 0.333 | **0.560** | **+0.227** | **+0.227** |
| Evaluation errors | 0 | Not recorded | **0** | — | — |

## Exact-Query Overlap

Only **12 of the 15 original queries** have exact query-text matches in v3. Comparing those same 12 prompts avoids attributing dataset-composition changes to runtime behavior.

| Metric | 12 queries in prior run | Same 12 queries in v3 | Change |
|---|---:|---:|---:|
| Average source recall | 0.639 | 0.639 | **0.000** |
| Average source precision | 0.667 | 0.583 | **-0.084** |
| Average numeric recall | 0.569 | 0.548 | **-0.021** |
| Strict passes | 5/12 | 4/12 | **-1 pass** |
| Strict pass rate | 0.417 | 0.333 | **-0.084** |

Across the 12 shared queries:

- Source recall changed on **0/12** queries.
- Source precision changed on **3/12** queries.
- Numeric recall changed on **3/12** queries.
- One query lost strict-pass status: v3 Q18, **Intel's R&D Spending and Operational Cutbacks (2023–2025)**, where numeric recall moved from 0.500 to 0.444.

## Added-Query Composition

The 38 v3 queries without exact counterparts in the prior run performed better than the shared subset:

| Metric | 38 added/non-identical queries |
|---|---:|
| Average source recall | **0.807** |
| Average source precision | **0.645** |
| Average numeric recall | **0.631** |
| Strict passes | **24/38** |
| Strict pass rate | **0.632** |

This easier/higher-performing added set drives most of the v3 aggregate improvement. The aggregate strict-pass increase therefore should not be interpreted as a pure application improvement.

## Interpretation

- **Stable:** source recall on identical prompts (exactly unchanged at 0.639).
- **Approximately stable:** numeric recall on identical prompts (down 0.021).
- **Less stable:** source precision and strict-pass rate on identical prompts (both down 0.084).
- **Not directly stable at suite level:** v3 has a materially different query mix, producing a 0.227 increase in aggregate strict-pass rate.
- **Operationally reliable run:** all 50 cases completed, no timeout/error rows remain, and the result is valid for comparison.

## Recommendation

Use the 50-query v3 suite as the new broader benchmark, but retain the 12-query exact-overlap slice as a longitudinal stability panel. Future changes should report both:

1. full v3 aggregate metrics, which measure broad benchmark performance; and
2. fixed-overlap metrics, which better isolate application changes and run-to-run nondeterminism.
