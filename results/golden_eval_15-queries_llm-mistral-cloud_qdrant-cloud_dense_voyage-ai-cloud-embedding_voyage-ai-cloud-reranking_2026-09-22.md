# Golden RAG Evaluation Report

**Run date:** 2026-09-22  
**Golden dataset:** rag-golden-queries.md  
**Source matching:** company aliases and `.pdf`/`.htm`/`.html` extensions normalized.

## Overall Results

| Metric | Result |
|---|---:|
| Queries evaluated | 15 |
| Evaluation errors | 0 |
| Valid for baseline comparison | Yes |
| Average source recall | 0.856 |
| Average source precision | 0.756 |
| Average numeric recall | 0.727 |
| Strict passes | 9/15 |
| Strict pass rate | 60.0% |

### Metric Definitions

- **Source recall:** fraction of required filing sources retrieved after relevance grading.
- **Source precision:** fraction of retrieved filing sources that were expected sources.
- **Numeric recall:** fraction of numeric values in the golden answer that also appear in the generated answer.
- **Strict pass:** all expected sources retrieved, numeric recall at least 0.5, and no fallback response.

## Per-Query Breakdown

| Q | Status | Source Recall | Source Precision | Numeric Recall | Retrieved / Kept Chunks | Fallback | Source Coverage |
|---:|:---:|---:|---:|---:|---:|:---:|---:|
| 1 | OK | 1.000 | 0.333 | 0.800 | 10 / 5 | No | 1/1 |
| 2 | OK | 1.000 | 0.667 | 1.000 | 10 / 3 | No | 2/2 |
| 3 | OK | 1.000 | 1.000 | 1.000 | 10 / 6 | No | 4/4 |
| 4 | OK | 1.000 | 1.000 | 1.000 | 10 / 8 | No | 1/1 |
| 5 | OK | 1.000 | 0.333 | 1.000 | 10 / 3 | No | 1/1 |
| 6 | OK | 1.000 | 1.000 | 1.000 | 10 / 7 | No | 3/3 |
| 7 | OK | 1.000 | 1.000 | 0.375 | 10 / 4 | No | 3/3 |
| 8 | OK | 1.000 | 1.000 | 0.857 | 10 / 10 | No | 4/4 |
| 9 | OK | 1.000 | 1.000 | 0.200 | 10 / 8 | No | 3/3 |
| 10 | OK | 1.000 | 1.000 | 0.714 | 10 / 7 | No | 3/3 |
| 11 | OK | 0.333 | 0.333 | 1.000 | 10 / 8 | No | 1/3 |
| 12 | OK | 0.500 | 0.500 | 0.364 | 10 / 2 | No | 1/2 |
| 13 | OK | 1.000 | 0.667 | 0.667 | 10 / 8 | No | 2/2 |
| 14 | OK | 0.500 | 1.000 | 0.500 | 10 / 1 | No | 1/2 |
| 15 | OK | 0.500 | 0.500 | 0.429 | 10 / 5 | No | 1/2 |

## Lowest-Scoring Queries

| Q | Combined Score | Source Recall | Numeric Recall | Title |
|---:|---:|---:|---:|---|
| 12 | 0.864 | 0.500 | 0.364 | Heavy Industrial Infrastructure CapEx vs. High-Tech AI R&D (Boeing vs. NVIDIA) |
| 15 | 0.929 | 0.500 | 0.429 | Industry Scale Comparison: Net Income vs. Net Loss in 2024 (JPMorgan Chase vs. Intel) |
| 14 | 1.000 | 0.500 | 0.500 | Artificial Intelligence as an Operational Opportunity vs. Operational Risk (Intel vs. JPMorgan Chase) |
| 9 | 1.200 | 1.000 | 0.200 | JPMorgan Chase's Asset Expansion and Balance Sheet Resiliency (2023–2025) |
| 11 | 1.333 | 0.333 | 1.000 | Fabless vs. IDM 2.0 Semiconductor Business Models (NVIDIA vs. Intel) |

## Highest-Scoring Queries

| Q | Combined Score | Source Recall | Numeric Recall | Title |
|---:|---:|---:|---:|---|
| 2 | 2.000 | 1.000 | 1.000 | Intel's RibbonFET and PowerVia Architectural Technologies |
| 3 | 2.000 | 1.000 | 1.000 | NVIDIA's Multi-Year Graphics Segment Performance |
| 4 | 2.000 | 1.000 | 1.000 | JPMorgan Chase's 2025 Net Interest Income Drivers |
| 5 | 2.000 | 1.000 | 1.000 | NVIDIA's Mellanox Acquisition Compliance Issue in China |
| 6 | 2.000 | 1.000 | 1.000 | Boeing's Commercial Airplanes Revenue & Deliveries Trend (2023–2025) |

## Query Details

### Q1: Boeing's 2023 Consolidated Performance

**Query:** What was Boeing's total consolidated revenue and GAAP net loss attributable to shareholders in 2023?

**Expected sources:** ba-2023  
**Retrieved sources:** ba-2023, ba-2024, ba-2025  
**Matched sources:** ba-2023

**Metrics:** source recall 1.000; source precision 0.333; numeric recall 0.800; fallback no.

### Q2: Intel's RibbonFET and PowerVia Architectural Technologies

**Query:** What are the two breakthrough transistor and power routing technologies introduced in Intel's 18A process node, and what does each do?

**Expected sources:** intc-2024, intc-2025  
**Retrieved sources:** intc-2023, intc-2024, intc-2025  
**Matched sources:** intc-2024, intc-2025

**Metrics:** source recall 1.000; source precision 0.667; numeric recall 1.000; fallback no.

### Q3: NVIDIA's Multi-Year Graphics Segment Performance

**Query:** What were NVIDIA's total segment revenues for the "Graphics" segment across the fiscal years 2023, 2024, 2025, and 2026?

**Expected sources:** nvda-2023, nvda-2024, nvda-2025, nvda-2026  
**Retrieved sources:** nvda-2023, nvda-2024, nvda-2025, nvda-2026  
**Matched sources:** nvda-2023, nvda-2024, nvda-2025, nvda-2026

**Metrics:** source recall 1.000; source precision 1.000; numeric recall 1.000; fallback no.

### Q4: JPMorgan Chase's 2025 Net Interest Income Drivers

**Query:** What was JPMorgan Chase's total Net Interest Income (NII) in 2025, and what were the primary positive and negative drivers of its performance compared to 2024?

**Expected sources:** jpm-2025  
**Retrieved sources:** jpm-2025  
**Matched sources:** jpm-2025

**Metrics:** source recall 1.000; source precision 1.000; numeric recall 1.000; fallback no.

### Q5: NVIDIA's Mellanox Acquisition Compliance Issue in China

**Query:** What was the preliminary finding published by China's antitrust regulators in September 2025 regarding NVIDIA's Mellanox acquisition?

**Expected sources:** nvda-2026  
**Retrieved sources:** nvda-2024, nvda-2025, nvda-2026  
**Matched sources:** nvda-2026

**Metrics:** source recall 1.000; source precision 0.333; numeric recall 1.000; fallback no.

### Q6: Boeing's Commercial Airplanes Revenue & Deliveries Trend (2023–2025)

**Query:** Trace the trend in Boeing’s Commercial Airplanes (BCA) segment revenue and commercial jet deliveries from 2023 to 2025. What was the core reason for the drop in 2024 and the rebound in 2025?

**Expected sources:** ba-2023, ba-2024, ba-2025  
**Retrieved sources:** ba-2023, ba-2024, ba-2025  
**Matched sources:** ba-2023, ba-2024, ba-2025

**Metrics:** source recall 1.000; source precision 1.000; numeric recall 1.000; fallback no.

### Q7: Intel's R&D Spending and Operational Cutbacks (2023–2025)

**Query:** How did Intel's Research and Development (R&D) spending evolve from 2023 to 2025? What operational drivers explained the significant spending shifts in 2025?

**Expected sources:** intc-2023, intc-2024, intc-2025  
**Retrieved sources:** intc-2023, intc-2024, intc-2025  
**Matched sources:** intc-2023, intc-2024, intc-2025

**Metrics:** source recall 1.000; source precision 1.000; numeric recall 0.375; fallback no.

### Q8: The Financial Impact of Geopolitical Export Controls on NVIDIA's Chinese Data Center Market

**Query:** How did U.S. export controls alter NVIDIA's Data Center revenue exposure in China from Fiscal Year 2023 to Fiscal Year 2026? What was the eventual competitive outcome?

**Expected sources:** nvda-2023, nvda-2024, nvda-2025, nvda-2026  
**Retrieved sources:** nvda-2023, nvda-2024, nvda-2025, nvda-2026  
**Matched sources:** nvda-2023, nvda-2024, nvda-2025, nvda-2026

**Metrics:** source recall 1.000; source precision 1.000; numeric recall 0.857; fallback no.

### Q9: JPMorgan Chase's Asset Expansion and Balance Sheet Resiliency (2023–2025)

**Query:** Track JPMorgan Chase’s period-end total assets, stockholders' equity, and total deposits across 2023, 2024, and 2025.

**Expected sources:** jpm-2023, jpm-2024, jpm-2025  
**Retrieved sources:** jpm-2023, jpm-2024, jpm-2025  
**Matched sources:** jpm-2023, jpm-2024, jpm-2025

**Metrics:** source recall 1.000; source precision 1.000; numeric recall 0.200; fallback no.

### Q10: Intel's Consolidated Revenues vs. Intel Foundry Segment Losses (2023–2025)

**Query:** Compare Intel's Consolidated Net Revenue against the Segment Operating Losses of the \"Intel Foundry\" business for the years 2023, 2024, and 2025.

**Expected sources:** intc-2023, intc-2024, intc-2025  
**Retrieved sources:** intc-2023, intc-2024, intc-2025  
**Matched sources:** intc-2023, intc-2024, intc-2025

**Metrics:** source recall 1.000; source precision 1.000; numeric recall 0.714; fallback no.

### Q11: Fabless vs. IDM 2.0 Semiconductor Business Models (NVIDIA vs. Intel)

**Query:** Contrast how NVIDIA and Intel describe their core manufacturing strategies and supply chain dependencies in their respective 2025/2026 reports.

**Expected sources:** intc-2025, nvda-2025, nvda-2026  
**Retrieved sources:** intc-2023, intc-2024, intc-2025  
**Matched sources:** intc-2025

**Metrics:** source recall 0.333; source precision 0.333; numeric recall 1.000; fallback no.

### Q12: Heavy Industrial Infrastructure CapEx vs. High-Tech AI R&D (Boeing vs. NVIDIA)

**Query:** Contrast Boeing's total 2025 capital expenditures across all operating segments with NVIDIA's total R&D expenses for Fiscal Year 2026 (calendar year 2025). What does this illustrate about their capital structure?

**Expected sources:** ba-2025, nvda-2026  
**Retrieved sources:** ba-2024, ba-2025  
**Matched sources:** ba-2025

**Metrics:** source recall 0.500; source precision 0.500; numeric recall 0.364; fallback no.

### Q13: Anatomy of an Unfavorable Year: Drivers of Massive 2024 Net Losses (Intel vs. Boeing)

**Query:** Both Intel and Boeing reported catastrophic net losses in their 2024 10-K filings. Compare and contrast the primary asset-level and operational \"unfavorable drivers\" that forced these losses.

**Expected sources:** ba-2024, intc-2024  
**Retrieved sources:** ba-2024, ba-2025, intc-2024  
**Matched sources:** ba-2024, intc-2024

**Metrics:** source recall 1.000; source precision 0.667; numeric recall 0.667; fallback no.

### Q14: Artificial Intelligence as an Operational Opportunity vs. Operational Risk (Intel vs. JPMorgan Chase)

**Query:** How do Intel and JPMorgan Chase differ in their 2025 disclosures regarding the impact of Artificial Intelligence (AI) on their corporate stability?

**Expected sources:** intc-2025, jpm-2025  
**Retrieved sources:** jpm-2025  
**Matched sources:** jpm-2025

**Metrics:** source recall 0.500; source precision 1.000; numeric recall 0.500; fallback no.

### Q15: Industry Scale Comparison: Net Income vs. Net Loss in 2024 (JPMorgan Chase vs. Intel)

**Query:** Contrast JPMorgan Chase's total consolidated GAAP net income with Intel's consolidated GAAP net loss for the year 2024.

**Expected sources:** intc-2024, jpm-2024  
**Retrieved sources:** jpm-2024, jpm-2025  
**Matched sources:** jpm-2024

**Metrics:** source recall 0.500; source precision 0.500; numeric recall 0.429; fallback no.
