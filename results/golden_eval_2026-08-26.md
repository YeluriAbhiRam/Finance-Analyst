# Golden Evaluation Report

Source JSON: golden_eval_2026-08-26.json

## Raw Summary (from JSON)

| Metric | Value |
|---|---:|
| run_date | 2026-08-26 |
| query_count | 15 |
| avg_source_recall | 0.0 |
| avg_source_precision | 0.0 |
| avg_numeric_recall | 0.561 |
| strict_pass_count | 0 |
| strict_pass_rate | 0.0 |

## Normalized Summary (aliases + extension-normalized sources)

| Metric | Value |
|---|---:|
| query_count | 15 |
| avg_source_recall_norm | 0.506 |
| avg_source_precision_norm | 0.633 |
| avg_numeric_recall | 0.561 |
| strict_pass_count | 2 |
| strict_pass_rate | 0.133 |

## Per-Query Metrics

| Q | Source Recall (norm) | Source Precision (norm) | Numeric Recall | Fallback | Matched Sources |
|---:|---:|---:|---:|:---:|---:|
| 1 | 0.000 | 0.000 | 0.600 | No | 0/1 |
| 2 | 0.500 | 0.500 | 1.000 | No | 1/2 |
| 3 | 0.250 | 1.000 | 0.750 | No | 1/4 |
| 4 | 1.000 | 0.333 | 1.000 | No | 1/1 |
| 5 | 0.000 | 0.000 | 0.500 | Yes | 0/1 |
| 6 | 0.667 | 1.000 | 0.583 | No | 2/3 |
| 7 | 0.667 | 1.000 | 0.500 | No | 2/3 |
| 8 | 1.000 | 1.000 | 0.714 | No | 4/4 |
| 9 | 0.667 | 1.000 | 0.200 | No | 2/3 |
| 10 | 0.667 | 1.000 | 0.500 | No | 2/3 |
| 11 | 0.667 | 0.667 | 1.000 | No | 2/3 |
| 12 | 0.000 | 0.000 | 0.182 | No | 0/2 |
| 13 | 0.500 | 0.500 | 0.500 | No | 1/2 |
| 14 | 0.500 | 1.000 | 0.250 | No | 1/2 |
| 15 | 0.500 | 0.500 | 0.143 | No | 1/2 |

## Worst 5 Queries

| Q | Score (SR+NR) | SR | NR | Matched | Fallback | Title |
|---:|---:|---:|---:|---:|:---:|---|
| 12 | 0.182 | 0.000 | 0.182 | 0/2 | No | Heavy Industrial Infrastructure CapEx vs. High-Tech AI R&D (Boeing vs. NVIDIA) |
| 5 | 0.500 | 0.000 | 0.500 | 0/1 | Yes | NVIDIA's Mellanox Acquisition Compliance Issue in China |
| 1 | 0.600 | 0.000 | 0.600 | 0/1 | No | Boeing's 2023 Consolidated Performance |
| 15 | 0.643 | 0.500 | 0.143 | 1/2 | No | Industry Scale Comparison: Net Income vs. Net Loss in 2024 (JPMorgan Chase vs. Intel) |
| 14 | 0.750 | 0.500 | 0.250 | 1/2 | No | Artificial Intelligence as an Operational Opportunity vs. Operational Risk (Intel vs. JPMorgan Chase) |

## Best 5 Queries

| Q | Score (SR+NR) | SR | NR | Matched | Fallback | Title |
|---:|---:|---:|---:|---:|:---:|---|
| 4 | 2.000 | 1.000 | 1.000 | 1/1 | No | JPMorgan Chase's 2025 Net Interest Income Drivers |
| 8 | 1.714 | 1.000 | 0.714 | 4/4 | No | The Financial Impact of Geopolitical Export Controls on NVIDIA's Chinese Data Center Market |
| 11 | 1.667 | 0.667 | 1.000 | 2/3 | No | Fabless vs. IDM 2.0 Semiconductor Business Models (NVIDIA vs. Intel) |
| 2 | 1.500 | 0.500 | 1.000 | 1/2 | No | Intel's RibbonFET and PowerVia Architectural Technologies |
| 6 | 1.250 | 0.667 | 0.583 | 2/3 | No | Boeing's Commercial Airplanes Revenue & Deliveries Trend (2023–2025) |
