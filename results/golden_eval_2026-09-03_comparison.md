# Golden Evaluation: Baseline vs Current

**Baseline:** `golden_eval_2026-09-03_baseline.json`  
**Current:** `golden_eval_2026-09-03.json`

## Overall Delta

| Metric | Baseline | Current | Delta | Verdict |
|---|---:|---:|---:|---|
| Average source recall | 0.656 | 0.622 | -0.034 | Regressed |
| Average source precision | 0.744 | 0.678 | -0.066 | Regressed |
| Average numeric recall | 0.557 | 0.574 | +0.017 | Improved |
| Strict pass count | 5.000 | 5.000 | +0.000 | Unchanged |
| Strict pass rate | 0.333 | 0.333 | +0.000 | Unchanged |

## Per-Query Delta

| Q | Source Recall Baseline → Current | Δ SR | Numeric Recall Baseline → Current | Δ NR | Fallback | Verdict |
|---:|---:|---:|---:|---:|:---:|---|
| 1 | 0.000 → 0.000 | +0.000 | 0.600 → 0.600 | +0.000 | No → No | Unchanged |
| 2 | 0.500 → 0.500 | +0.000 | 1.000 → 1.000 | +0.000 | No → No | Unchanged |
| 3 | 1.000 → 1.000 | +0.000 | 0.875 → 0.875 | +0.000 | No → No | Unchanged |
| 4 | 1.000 → 1.000 | +0.000 | 1.000 → 1.000 | +0.000 | No → No | Unchanged |
| 5 | 0.000 → 0.000 | +0.000 | 1.000 → 1.000 | +0.000 | No → No | Unchanged |
| 6 | 1.000 → 1.000 | +0.000 | 0.583 → 0.583 | +0.000 | No → No | Unchanged |
| 7 | 1.000 → 1.000 | +0.000 | 0.500 → 0.500 | +0.000 | No → No | Unchanged |
| 8 | 1.000 → 1.000 | +0.000 | 0.857 → 0.857 | +0.000 | No → No | Unchanged |
| 9 | 1.000 → 1.000 | +0.000 | 0.200 → 0.200 | +0.000 | No → No | Unchanged |
| 10 | 0.667 → 0.667 | +0.000 | 0.500 → 0.500 | +0.000 | No → No | Unchanged |
| 11 | 0.667 → 0.667 | +0.000 | 0.500 → 0.500 | +0.000 | No → No | Unchanged |
| 12 | 0.500 → 0.000 | -0.500 | 0.182 → 0.182 | +0.000 | No → No | Regressed |
| 13 | 0.500 → 0.500 | +0.000 | 0.417 → 0.417 | +0.000 | No → No | Unchanged |
| 14 | 0.500 → 0.500 | +0.000 | 0.000 → 0.250 | +0.250 | No → No | Improved |
| 15 | 0.500 → 0.500 | +0.000 | 0.143 → 0.143 | +0.000 | No → No | Unchanged |

## Verdict

- Improved queries: Q14
- Regressed queries: Q12
- Unchanged queries: Q1, Q2, Q3, Q4, Q5, Q6, Q7, Q8, Q9, Q10, Q11, Q13, Q15
