# Golden RAG Evaluation — Current vs. Baseline

## Validation

- Current run: 15/15 queries completed
- Evaluation errors: 0
- Valid for baseline comparison: Yes
- Baseline: `golden_eval_2026-09-03_baseline.json`
- Current: `golden_eval_2026-09-03.json`

## Overall Comparison

| Metric | Baseline | Current | Change | Verdict |
|---|---:|---:|---:|---|
| Average source recall | 0.656 | 0.622 | -0.034 | Regressed |
| Average source precision | 0.744 | 0.700 | -0.044 | Regressed |
| Average numeric recall | 0.557 | 0.583 | +0.026 | Improved |
| Strict passes | 5/15 | 5/15 | 0 | Unchanged |
| Strict pass rate | 33.3% | 33.3% | 0.0 pp | Unchanged |

## Changed Queries

Only five queries changed on the measured metrics.

| Query | Metric | Baseline | Current | Change |
|---:|---|---:|---:|---:|
| Q4 | Source precision | 0.500 | 1.000 | +0.500 |
| Q8 | Numeric recall | 0.857 | 1.000 | +0.143 |
| Q12 | Source recall | 0.500 | 0.000 | -0.500 |
| Q12 | Source precision | 0.500 | 0.000 | -0.500 |
| Q14 | Numeric recall | 0.000 | 0.250 | +0.250 |
| Q15 | Source precision | 1.000 | 0.333 | -0.667 |

## Strict-Pass Stability

The strict-pass set is unchanged in both runs: Q3, Q4, Q6, Q7, and Q8.

## Verdict

The current application is **mixed and not an overall improvement over the baseline**.

Answer generation improved slightly, with average numeric recall rising by 0.026. Retrieval quality declined more noticeably: source recall fell by 0.034 and source precision fell by 0.044. The strict pass rate remained unchanged at 33.3%.

The largest actionable regression is Q12, which lost all expected-source coverage. Q15 also retained its source recall but added unexpected sources, reducing precision from 1.000 to 0.333. The clearest gains are Q4 source precision and Q8/Q14 numeric recall.

**Recommendation:** keep the existing official baseline. Investigate Q12 multi-company retrieval and Q15 irrelevant-source admission before promoting the current run.
