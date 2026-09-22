# Golden RAG Evaluation Report

**Run date:** 2026-09-22  
**Golden dataset:** rag-golden-queries-v3.md  
**Source matching:** company aliases and `.pdf`/`.htm`/`.html` extensions normalized.

## Overall Results

| Metric | Result |
|---|---:|
| Queries evaluated | 50 |
| Evaluation errors | 41 |
| Valid for baseline comparison | No |
| Average source recall | 0.147 |
| Average source precision | 0.117 |
| Average numeric recall | 0.128 |
| Strict passes | 5/50 |
| Strict pass rate | 10.0% |

### Metric Definitions

- **Source recall:** fraction of required filing sources retrieved after relevance grading.
- **Source precision:** fraction of retrieved filing sources that were expected sources.
- **Numeric recall:** fraction of numeric values in the golden answer that also appear in the generated answer.
- **Strict pass:** all expected sources retrieved, numeric recall at least 0.5, and no fallback response.

## Per-Query Breakdown

| Q | Status | Source Recall | Source Precision | Numeric Recall | Retrieved / Kept Chunks | Fallback | Source Coverage |
|---:|:---:|---:|---:|---:|---:|:---:|---:|
| 1 | OK | 1.000 | 0.333 | 0.800 | 10 / 5 | No | 1/1 |
| 2 | OK | 1.000 | 0.667 | 1.000 | 10 / 4 | No | 2/2 |
| 3 | OK | 1.000 | 1.000 | 1.000 | 10 / 8 | No | 1/1 |
| 4 | Error | 0.000 | 0.000 | 0.000 | 0 / 0 | No | 0/1 |
| 5 | Error | 0.000 | 0.000 | 0.000 | 0 / 0 | No | 0/1 |
| 6 | Error | 0.000 | 0.000 | 0.000 | 0 / 0 | No | 0/1 |
| 7 | Error | 0.000 | 0.000 | 0.000 | 0 / 0 | No | 0/1 |
| 8 | Error | 0.000 | 0.000 | 0.000 | 0 / 0 | No | 0/2 |
| 9 | Error | 0.000 | 0.000 | 0.000 | 0 / 0 | No | 0/1 |
| 10 | Error | 0.000 | 0.000 | 0.000 | 0 / 0 | No | 0/1 |
| 11 | Error | 0.000 | 0.000 | 0.000 | 0 / 0 | No | 0/1 |
| 12 | Error | 0.000 | 0.000 | 0.000 | 0 / 0 | No | 0/1 |
| 13 | Error | 0.000 | 0.000 | 0.000 | 0 / 0 | No | 0/1 |
| 14 | Error | 0.000 | 0.000 | 0.000 | 0 / 0 | No | 0/1 |
| 15 | Error | 0.000 | 0.000 | 0.000 | 0 / 0 | No | 0/1 |
| 16 | Error | 0.000 | 0.000 | 0.000 | 0 / 0 | No | 0/3 |
| 17 | Error | 0.000 | 0.000 | 0.000 | 0 / 0 | No | 0/3 |
| 18 | OK | 1.000 | 1.000 | 0.333 | 10 / 4 | No | 3/3 |
| 19 | OK | 1.000 | 0.750 | 1.000 | 10 / 10 | No | 3/3 |
| 20 | Error | 0.000 | 0.000 | 0.000 | 0 / 0 | No | 0/3 |
| 21 | Error | 0.000 | 0.000 | 0.000 | 0 / 0 | No | 0/3 |
| 22 | Error | 0.000 | 0.000 | 0.000 | 0 / 0 | No | 0/3 |
| 23 | Error | 0.000 | 0.000 | 0.000 | 0 / 0 | No | 0/3 |
| 24 | Error | 0.000 | 0.000 | 0.000 | 0 / 0 | No | 0/3 |
| 25 | Error | 0.000 | 0.000 | 0.000 | 0 / 0 | No | 0/3 |
| 26 | Error | 0.000 | 0.000 | 0.000 | 0 / 0 | No | 0/3 |
| 27 | Error | 0.000 | 0.000 | 0.000 | 0 / 0 | No | 0/3 |
| 28 | Error | 0.000 | 0.000 | 0.000 | 0 / 0 | No | 0/3 |
| 29 | Error | 0.000 | 0.000 | 0.000 | 0 / 0 | No | 0/3 |
| 30 | OK | 1.000 | 0.750 | 0.500 | 10 / 4 | No | 3/3 |
| 31 | OK | 0.333 | 0.333 | 1.000 | 10 / 8 | No | 1/3 |
| 32 | Error | 0.000 | 0.000 | 0.000 | 0 / 0 | No | 0/2 |
| 33 | Error | 0.000 | 0.000 | 0.000 | 0 / 0 | No | 0/2 |
| 34 | Error | 0.000 | 0.000 | 0.000 | 0 / 0 | No | 0/2 |
| 35 | OK | 0.500 | 0.500 | 0.429 | 10 / 5 | No | 1/2 |
| 36 | OK | 0.500 | 0.500 | 0.333 | 10 / 2 | No | 1/2 |
| 37 | Error | 0.000 | 0.000 | 0.000 | 0 / 0 | No | 0/3 |
| 38 | Error | 0.000 | 0.000 | 0.000 | 0 / 0 | No | 0/3 |
| 39 | Error | 0.000 | 0.000 | 0.000 | 0 / 0 | No | 0/3 |
| 40 | Error | 0.000 | 0.000 | 0.000 | 0 / 0 | No | 0/2 |
| 41 | Error | 0.000 | 0.000 | 0.000 | 0 / 0 | No | 0/1 |
| 42 | Error | 0.000 | 0.000 | 0.000 | 0 / 0 | No | 0/1 |
| 43 | Error | 0.000 | 0.000 | 0.000 | 0 / 0 | No | 0/1 |
| 44 | Error | 0.000 | 0.000 | 0.000 | 0 / 0 | No | 0/1 |
| 45 | Error | 0.000 | 0.000 | 0.000 | 0 / 0 | No | 0/1 |
| 46 | Error | 0.000 | 0.000 | 0.000 | 0 / 0 | No | 0/1 |
| 47 | Error | 0.000 | 0.000 | 0.000 | 0 / 0 | No | 0/1 |
| 48 | Error | 0.000 | 0.000 | 0.000 | 0 / 0 | No | 0/1 |
| 49 | Error | 0.000 | 0.000 | 0.000 | 0 / 0 | No | 0/3 |
| 50 | Error | 0.000 | 0.000 | 0.000 | 0 / 0 | No | 0/2 |

## Lowest-Scoring Queries

| Q | Combined Score | Source Recall | Numeric Recall | Title |
|---:|---:|---:|---:|---|
| 4 | 0.000 | 0.000 | 0.000 | NVIDIA's Mellanox Acquisition Compliance Issue in China |
| 5 | 0.000 | 0.000 | 0.000 | NVIDIA's Gross Margin Impact from Low-Yielding Material |
| 6 | 0.000 | 0.000 | 0.000 | Intel's 2024 Non-Cash Asset Impairment for Intel 7 |
| 7 | 0.000 | 0.000 | 0.000 | Boeing's T-7A Red Hawk 2024 Reach-Forward Losses |
| 8 | 0.000 | 0.000 | 0.000 | JPMorgan's Acquisition of First Republic Bargain Purchase Gain |

## Highest-Scoring Queries

| Q | Combined Score | Source Recall | Numeric Recall | Title |
|---:|---:|---:|---:|---|
| 2 | 2.000 | 1.000 | 1.000 | Intel's RibbonFET and PowerVia Architectural Technologies |
| 3 | 2.000 | 1.000 | 1.000 | JPMorgan Chase's 2025 Net Interest Income Drivers |
| 19 | 2.000 | 1.000 | 1.000 | The Financial Impact of Geopolitical Export Controls on NVIDIA's Chinese Data Center Market |
| 1 | 1.800 | 1.000 | 0.800 | Boeing's 2023 Consolidated Performance |
| 30 | 1.500 | 1.000 | 0.500 | NVIDIA's Capital Expenditures and Land Additions (FY 2024–FY 2026) |

## Query Details

### Q1: Boeing's 2023 Consolidated Performance

**Query:** What was Boeing's total consolidated revenue and GAAP net loss attributable to shareholders in 2023?

**Expected sources:** ba-2023  
**Retrieved sources:** ba-2023, ba-2024, ba-2025  
**Matched sources:** ba-2023

**Metrics:** source recall 1.000; source precision 0.333; numeric recall 0.800; fallback no.

### Q2: Intel's RibbonFET and PowerVia Architectural Technologies

**Query:** What are the two breakthrough transistor and power routing technologies introduced in Intel's 18A/20A process nodes, and what does each do?

**Expected sources:** intc-2024, intc-2025  
**Retrieved sources:** intc-2023, intc-2024, intc-2025  
**Matched sources:** intc-2024, intc-2025

**Metrics:** source recall 1.000; source precision 0.667; numeric recall 1.000; fallback no.

### Q3: JPMorgan Chase's 2025 Net Interest Income Drivers

**Query:** What was JPMorgan Chase's total Net Interest Income (NII) in 2025, and what were the primary positive and negative drivers of its performance compared to 2024?

**Expected sources:** jpm-2025  
**Retrieved sources:** jpm-2025  
**Matched sources:** jpm-2025

**Metrics:** source recall 1.000; source precision 1.000; numeric recall 1.000; fallback no.

### Q4: NVIDIA's Mellanox Acquisition Compliance Issue in China

**Query:** What was the preliminary finding published by China's antitrust regulators in September 2025 regarding NVIDIA's Mellanox acquisition?

**Expected sources:** nvda-2026  
**Retrieved sources:** None  
**Matched sources:** None

**Metrics:** source recall 0.000; source precision 0.000; numeric recall 0.000; fallback no.

**Evaluation error:** HTTPStatusError: Error response 429 while fetching https://api.mistral.ai/v1/chat/completions: {"object":"error","message":"Rate limit exceeded","type":"rate_limited","param":null,"code":"1300","raw_status_code":429}

### Q5: NVIDIA's Gross Margin Impact from Low-Yielding Material

**Query:** Which specific architecture caused a negative impact on NVIDIA's gross margins in the second quarter of fiscal year 2025 due to low-yielding material?

**Expected sources:** nvda-2025  
**Retrieved sources:** None  
**Matched sources:** None

**Metrics:** source recall 0.000; source precision 0.000; numeric recall 0.000; fallback no.

**Evaluation error:** HTTPStatusError: Error response 429 while fetching https://api.mistral.ai/v1/chat/completions: {"object":"error","message":"Rate limit exceeded","type":"rate_limited","param":null,"code":"1300","raw_status_code":429}

### Q6: Intel's 2024 Non-Cash Asset Impairment for Intel 7

**Query:** What was the size of the non-cash asset impairment charge recognized by Intel in the third quarter of 2024, and which manufacturing process node did it primarily target?

**Expected sources:** intc-2024  
**Retrieved sources:** None  
**Matched sources:** None

**Metrics:** source recall 0.000; source precision 0.000; numeric recall 0.000; fallback no.

**Evaluation error:** HTTPStatusError: Error response 429 while fetching https://api.mistral.ai/v1/chat/completions: {"object":"error","message":"Rate limit exceeded","type":"rate_limited","param":null,"code":"1300","raw_status_code":429}

### Q7: Boeing's T-7A Red Hawk 2024 Reach-Forward Losses

**Query:** What was the total reach-forward loss recorded by Boeing on the T-7A Red Hawk program in 2024, and what was the main cost driver?

**Expected sources:** ba-2024  
**Retrieved sources:** None  
**Matched sources:** None

**Metrics:** source recall 0.000; source precision 0.000; numeric recall 0.000; fallback no.

**Evaluation error:** HTTPStatusError: Error response 429 while fetching https://api.mistral.ai/v1/chat/completions: {"object":"error","message":"Rate limit exceeded","type":"rate_limited","param":null,"code":"1300","raw_status_code":429}

### Q8: JPMorgan's Acquisition of First Republic Bargain Purchase Gain

**Query:** What was the final bargain purchase gain recognized by JPMorgan Chase for the First Republic Bank acquisition, and how much did it change from the preliminary estimate?

**Expected sources:** jpm-2024, jpm-2025  
**Retrieved sources:** None  
**Matched sources:** None

**Metrics:** source recall 0.000; source precision 0.000; numeric recall 0.000; fallback no.

**Evaluation error:** HTTPStatusError: Error response 429 while fetching https://api.mistral.ai/v1/chat/completions: {"object":"error","message":"Rate limit exceeded","type":"rate_limited","param":null,"code":"1300","raw_status_code":429}

### Q9: NVIDIA's Useful Life Accounting Estimate Change in FY24

**Query:** What was the estimated dollar benefit to NVIDIA's fiscal year 2024 operating income resulting from the change in the useful lives of its server and network equipment in February 2023?

**Expected sources:** nvda-2023  
**Retrieved sources:** None  
**Matched sources:** None

**Metrics:** source recall 0.000; source precision 0.000; numeric recall 0.000; fallback no.

**Evaluation error:** HTTPStatusError: Error response 429 while fetching https://api.mistral.ai/v1/chat/completions: {"object":"error","message":"Rate limit exceeded","type":"rate_limited","param":null,"code":"1300","raw_status_code":429}

### Q10: Intel's Apollo Fab 34 Liquidated Damages Clause

**Query:** What is the maximum total amount of delay-related liquidated damages Intel could be required to pay Apollo regarding the construction of Fab 34 in Ireland, and when do these damages begin?

**Expected sources:** intc-2025  
**Retrieved sources:** None  
**Matched sources:** None

**Metrics:** source recall 0.000; source precision 0.000; numeric recall 0.000; fallback no.

**Evaluation error:** HTTPStatusError: Error response 429 while fetching https://api.mistral.ai/v1/chat/completions: {"object":"error","message":"Rate limit exceeded","type":"rate_limited","param":null,"code":"1300","raw_status_code":429}

### Q11: Boeing's KC-46A Tanker 2024 Reach-Forward Losses

**Query:** What was the total reach-forward loss recognized by Boeing on the KC-46A Tanker program in 2024, and how much of this loss was recorded in the fourth quarter?

**Expected sources:** ba-2024  
**Retrieved sources:** None  
**Matched sources:** None

**Metrics:** source recall 0.000; source precision 0.000; numeric recall 0.000; fallback no.

**Evaluation error:** HTTPStatusError: Error response 429 while fetching https://api.mistral.ai/v1/chat/completions: {"object":"error","message":"Rate limit exceeded","type":"rate_limited","param":null,"code":"1300","raw_status_code":429}

### Q12: JPMorgan's FDIC Settlement Gain in Q1 2025

**Query:** What was the net gain recorded by JPMorgan Chase in the first quarter of 2025 resulting from its settlement agreement with the FDIC regarding outstanding First Republic acquisition items?

**Expected sources:** jpm-2025  
**Retrieved sources:** None  
**Matched sources:** None

**Metrics:** source recall 0.000; source precision 0.000; numeric recall 0.000; fallback no.

**Evaluation error:** HTTPStatusError: Error response 429 while fetching https://api.mistral.ai/v1/chat/completions: {"object":"error","message":"Rate limit exceeded","type":"rate_limited","param":null,"code":"1300","raw_status_code":429}

### Q13: NVIDIA's Goodwill Allocation Across Reporting Units in FY25

**Query:** What was the total goodwill allocated to NVIDIA's "Compute & Networking" reporting unit as of January 26, 2025?

**Expected sources:** nvda-2025  
**Retrieved sources:** None  
**Matched sources:** None

**Metrics:** source recall 0.000; source precision 0.000; numeric recall 0.000; fallback no.

**Evaluation error:** HTTPStatusError: Error response 429 while fetching https://api.mistral.ai/v1/chat/completions: {"object":"error","message":"Rate limit exceeded","type":"rate_limited","param":null,"code":"1300","raw_status_code":429}

### Q14: Intel's Mobileye Goodwill Impairment in 2024

**Query:** What was the non-cash goodwill impairment charge recognized by Intel in 2024 for its Mobileye reporting unit, and what is its remaining recorded goodwill?

**Expected sources:** intc-2024  
**Retrieved sources:** None  
**Matched sources:** None

**Metrics:** source recall 0.000; source precision 0.000; numeric recall 0.000; fallback no.

**Evaluation error:** HTTPStatusError: Error response 429 while fetching https://api.mistral.ai/v1/chat/completions: {"object":"error","message":"Rate limit exceeded","type":"rate_limited","param":null,"code":"1300","raw_status_code":429}

### Q15: Boeing's Digital Aviation Solutions Divestiture Gain in 2025

**Query:** What was the primary driver of the increase in Boeing Global Services (BGS) earnings from operations in 2025?

**Expected sources:** ba-2025  
**Retrieved sources:** None  
**Matched sources:** None

**Metrics:** source recall 0.000; source precision 0.000; numeric recall 0.000; fallback no.

**Evaluation error:** HTTPStatusError: Error response 429 while fetching https://api.mistral.ai/v1/chat/completions: {"object":"error","message":"Rate limit exceeded","type":"rate_limited","param":null,"code":"1300","raw_status_code":429}

### Q16: NVIDIA's Multi-Year Graphics Segment Performance

**Query:** What were NVIDIA's total segment revenues for the "Graphics" segment across the fiscal years 2023, 2024, 2025, and 2026?

**Expected sources:** nvda-2024, nvda-2025, nvda-2026  
**Retrieved sources:** None  
**Matched sources:** None

**Metrics:** source recall 0.000; source precision 0.000; numeric recall 0.000; fallback no.

**Evaluation error:** HTTPStatusError: Error response 429 while fetching https://api.mistral.ai/v1/chat/completions: {"object":"error","message":"Rate limit exceeded","type":"rate_limited","param":null,"code":"1300","raw_status_code":429}

### Q17: Boeing's Commercial Airplanes Revenue & Deliveries Trend (2023–2025)

**Query:** Trace the trend in Boeing’s Commercial Airplanes (BCA) segment revenue and commercial jet deliveries from 2023 to 2025. What was the core reason for the drop in 2024 and the rebound in 2025?

**Expected sources:** ba-2023, ba-2024, ba-2025  
**Retrieved sources:** None  
**Matched sources:** None

**Metrics:** source recall 0.000; source precision 0.000; numeric recall 0.000; fallback no.

**Evaluation error:** HTTPStatusError: Error response 429 while fetching https://api.mistral.ai/v1/chat/completions: {"object":"error","message":"Rate limit exceeded","type":"rate_limited","param":null,"code":"1300","raw_status_code":429}

### Q18: Intel's R&D Spending and Operational Cutbacks (2023–2025)

**Query:** How did Intel's Research and Development (R&D) spending evolve from 2023 to 2025? What operational drivers explained the significant spending shifts in 2025?

**Expected sources:** intc-2023, intc-2024, intc-2025  
**Retrieved sources:** intc-2023, intc-2024, intc-2025  
**Matched sources:** intc-2023, intc-2024, intc-2025

**Metrics:** source recall 1.000; source precision 1.000; numeric recall 0.333; fallback no.

### Q19: The Financial Impact of Geopolitical Export Controls on NVIDIA's Chinese Data Center Market

**Query:** How did U.S. export controls alter NVIDIA's Data Center revenue exposure in China from Fiscal Year 2023 to Fiscal Year 2026? What was the eventual competitive outcome?

**Expected sources:** nvda-2024, nvda-2025, nvda-2026  
**Retrieved sources:** nvda-2023, nvda-2024, nvda-2025, nvda-2026  
**Matched sources:** nvda-2024, nvda-2025, nvda-2026

**Metrics:** source recall 1.000; source precision 0.750; numeric recall 1.000; fallback no.

### Q20: JPMorgan Chase's Asset Expansion and Balance Sheet Resiliency (2023–2025)

**Query:** Track JPMorgan Chase’s period-end total assets, stockholders' equity, and total deposits across 2023, 2024, and 2025.

**Expected sources:** jpm-2023, jpm-2024, jpm-2025  
**Retrieved sources:** None  
**Matched sources:** None

**Metrics:** source recall 0.000; source precision 0.000; numeric recall 0.000; fallback no.

**Evaluation error:** HTTPStatusError: Error response 429 while fetching https://api.mistral.ai/v1/chat/completions: {"object":"error","message":"Rate limit exceeded","type":"rate_limited","param":null,"code":"1300","raw_status_code":429}

### Q21: Intel's Consolidated Revenues vs. Intel Foundry Segment Losses (2023–2025)

**Query:** Compare Intel's Consolidated Net Revenue against the Segment Operating Losses of the "Intel Foundry" business for the years 2023, 2024, and 2025.

**Expected sources:** intc-2023, intc-2024, intc-2025  
**Retrieved sources:** None  
**Matched sources:** None

**Metrics:** source recall 0.000; source precision 0.000; numeric recall 0.000; fallback no.

**Evaluation error:** HTTPStatusError: Error response 429 while fetching https://api.mistral.ai/v1/chat/completions: {"object":"error","message":"Rate limit exceeded","type":"rate_limited","param":null,"code":"1300","raw_status_code":429}

### Q22: Boeing's Multi-Year Reach-Forward Losses on the VC-25B Program

**Query:** Trace the reach-forward loss adjustments made by Boeing on the VC-25B Presidential Aircraft program across the years 2023, 2024, and 2025.

**Expected sources:** ba-2023, ba-2024, ba-2025  
**Retrieved sources:** None  
**Matched sources:** None

**Metrics:** source recall 0.000; source precision 0.000; numeric recall 0.000; fallback no.

**Evaluation error:** HTTPStatusError: Error response 429 while fetching https://api.mistral.ai/v1/chat/completions: {"object":"error","message":"Rate limit exceeded","type":"rate_limited","param":null,"code":"1300","raw_status_code":429}

### Q23: Intel's Segment Revenue Trend for Client Computing (CCG) vs. DCAI (2023–2025)

**Query:** Trace the segment revenue trends for Intel's Client Computing Group (CCG) and Data Center and AI (DCAI) segments from 2023 to 2025.

**Expected sources:** intc-2023, intc-2024, intc-2025  
**Retrieved sources:** None  
**Matched sources:** None

**Metrics:** source recall 0.000; source precision 0.000; numeric recall 0.000; fallback no.

**Evaluation error:** HTTPStatusError: Error response 429 while fetching https://api.mistral.ai/v1/chat/completions: {"object":"error","message":"Rate limit exceeded","type":"rate_limited","param":null,"code":"1300","raw_status_code":429}

### Q24: Boeing's R&D Spending Trajectory (2023–2025)

**Query:** Trace Boeing's total Research and Development (R&D) expense from 2023 to 2025. What segment drove the shifts?

**Expected sources:** ba-2023, ba-2024, ba-2025  
**Retrieved sources:** None  
**Matched sources:** None

**Metrics:** source recall 0.000; source precision 0.000; numeric recall 0.000; fallback no.

**Evaluation error:** HTTPStatusError: Error response 429 while fetching https://api.mistral.ai/v1/chat/completions: {"object":"error","message":"Rate limit exceeded","type":"rate_limited","param":null,"code":"1300","raw_status_code":429}

### Q25: NVIDIA's Gross Margin Trajectory (FY 2024–FY 2026)

**Query:** Track the gross margin percentage of NVIDIA across the fiscal years 2024, 2025, and 2026.

**Expected sources:** nvda-2024, nvda-2025, nvda-2026  
**Retrieved sources:** None  
**Matched sources:** None

**Metrics:** source recall 0.000; source precision 0.000; numeric recall 0.000; fallback no.

**Evaluation error:** HTTPStatusError: Error response 429 while fetching https://api.mistral.ai/v1/chat/completions: {"object":"error","message":"Rate limit exceeded","type":"rate_limited","param":null,"code":"1300","raw_status_code":429}

### Q26: JPMorgan Chase's Consolidated GAAP Net Income Trend (2023–2025)

**Query:** What was JPMorgan Chase's consolidated GAAP net income in 2023, 2024, and 2025?

**Expected sources:** jpm-2023, jpm-2024, jpm-2025  
**Retrieved sources:** None  
**Matched sources:** None

**Metrics:** source recall 0.000; source precision 0.000; numeric recall 0.000; fallback no.

**Evaluation error:** HTTPStatusError: Error response 429 while fetching https://api.mistral.ai/v1/chat/completions: {"object":"error","message":"Rate limit exceeded","type":"rate_limited","param":null,"code":"1300","raw_status_code":429}

### Q27: Intel's Consolidated Gross Profit Trend (2023–2025)

**Query:** Trace the trend of Intel's consolidated gross profit from 2023 to 2025.

**Expected sources:** intc-2023, intc-2024, intc-2025  
**Retrieved sources:** None  
**Matched sources:** None

**Metrics:** source recall 0.000; source precision 0.000; numeric recall 0.000; fallback no.

**Evaluation error:** HTTPStatusError: Error response 429 while fetching https://api.mistral.ai/v1/chat/completions: {"object":"error","message":"Rate limit exceeded","type":"rate_limited","param":null,"code":"1300","raw_status_code":429}

### Q28: Boeing's Total Backlog Value and Distribution (2023–2025)

**Query:** Trace Boeing's year-end total backlog value and the portion allocated to Commercial Airplanes (BCA) from 2023 to 2025.

**Expected sources:** ba-2023, ba-2024, ba-2025  
**Retrieved sources:** None  
**Matched sources:** None

**Metrics:** source recall 0.000; source precision 0.000; numeric recall 0.000; fallback no.

**Evaluation error:** HTTPStatusError: Error response 429 while fetching https://api.mistral.ai/v1/chat/completions: {"object":"error","message":"Rate limit exceeded","type":"rate_limited","param":null,"code":"1300","raw_status_code":429}

### Q29: JPMorgan Chase's Allowance for Credit Losses (2023–2025)

**Query:** What was JPMorgan Chase's period-end allowance for credit losses across 2023, 2024, and 2025?

**Expected sources:** jpm-2023, jpm-2024, jpm-2025  
**Retrieved sources:** None  
**Matched sources:** None

**Metrics:** source recall 0.000; source precision 0.000; numeric recall 0.000; fallback no.

**Evaluation error:** HTTPStatusError: Error response 429 while fetching https://api.mistral.ai/v1/chat/completions: {"object":"error","message":"Rate limit exceeded","type":"rate_limited","param":null,"code":"1300","raw_status_code":429}

### Q30: NVIDIA's Capital Expenditures and Land Additions (FY 2024–FY 2026)

**Query:** Track NVIDIA's total purchases of property and equipment (CapEx) across fiscal years 2024, 2025, and 2026.

**Expected sources:** nvda-2024, nvda-2025, nvda-2026  
**Retrieved sources:** nvda-2023, nvda-2024, nvda-2025, nvda-2026  
**Matched sources:** nvda-2024, nvda-2025, nvda-2026

**Metrics:** source recall 1.000; source precision 0.750; numeric recall 0.500; fallback no.

### Q31: Fabless vs. IDM 2.0 Semiconductor Business Models (NVIDIA vs. Intel)

**Query:** Contrast how NVIDIA and Intel describe their core manufacturing strategies and supply chain dependencies in their respective 2025/2026 reports.

**Expected sources:** intc-2025, nvda-2025, nvda-2026  
**Retrieved sources:** intc-2023, intc-2024, intc-2025  
**Matched sources:** intc-2025

**Metrics:** source recall 0.333; source precision 0.333; numeric recall 1.000; fallback no.

### Q32: Heavy Industrial Infrastructure CapEx vs. High-Tech AI R&D (Boeing vs. NVIDIA)

**Query:** Contrast Boeing's total 2025 capital expenditures across all operating segments with NVIDIA's total R&D expenses for Fiscal Year 2026 (calendar year 2025). What does this illustrate about their capital structure?

**Expected sources:** ba-2025, nvda-2026  
**Retrieved sources:** None  
**Matched sources:** None

**Metrics:** source recall 0.000; source precision 0.000; numeric recall 0.000; fallback no.

**Evaluation error:** HTTPStatusError: Error response 429 while fetching https://api.mistral.ai/v1/chat/completions: {"object":"error","message":"Rate limit exceeded","type":"rate_limited","param":null,"code":"1300","raw_status_code":429}

### Q33: Anatomy of an Unfavorable Year: Drivers of Massive 2024 Net Losses (Intel vs. Boeing)

**Query:** Both Intel and Boeing reported catastrophic net losses in their 2024 10-K filings. Compare and contrast the primary asset-level and operational "unfavorable drivers" that forced these losses.

**Expected sources:** ba-2024, intc-2024  
**Retrieved sources:** None  
**Matched sources:** None

**Metrics:** source recall 0.000; source precision 0.000; numeric recall 0.000; fallback no.

**Evaluation error:** HTTPStatusError: Error response 429 while fetching https://api.mistral.ai/v1/chat/completions: {"object":"error","message":"Rate limit exceeded","type":"rate_limited","param":null,"code":"1300","raw_status_code":429}

### Q34: Artificial Intelligence as an Operational Opportunity vs. Operational Risk (Intel vs. JPMorgan Chase)

**Query:** How do Intel and JPMorgan Chase differ in their 2025 disclosures regarding the impact of Artificial Intelligence (AI) on their corporate stability?

**Expected sources:** intc-2025, jpm-2025  
**Retrieved sources:** None  
**Matched sources:** None

**Metrics:** source recall 0.000; source precision 0.000; numeric recall 0.000; fallback no.

**Evaluation error:** HTTPStatusError: Error response 429 while fetching https://api.mistral.ai/v1/chat/completions: {"object":"error","message":"Rate limit exceeded","type":"rate_limited","param":null,"code":"1300","raw_status_code":429}

### Q35: Industry Scale Comparison: Net Income vs. Net Loss in 2024 (JPMorgan Chase vs. Intel)

**Query:** Contrast JPMorgan Chase's total consolidated GAAP net income with Intel's consolidated GAAP net loss for the year 2024.

**Expected sources:** intc-2024, jpm-2024  
**Retrieved sources:** jpm-2024, jpm-2025  
**Matched sources:** jpm-2024

**Metrics:** source recall 0.500; source precision 0.500; numeric recall 0.429; fallback no.

### Q36: Capital Expenditure vs. Operational Squeeze: Interest Capitalization (Intel vs. Boeing)

**Query:** Contrast how Intel and Boeing leverage capitalized interest to offset their interest expenses in 2024.

**Expected sources:** ba-2024, intc-2024  
**Retrieved sources:** ba-2024, ba-2025  
**Matched sources:** ba-2024

**Metrics:** source recall 0.500; source precision 0.500; numeric recall 0.333; fallback no.

### Q37: Headcount Restructuring Plans (Intel vs. Boeing)

**Query:** Compare and contrast the workforce reduction targets and restructuring charges disclosed by Intel and Boeing in their 2024/2025 filings.

**Expected sources:** ba-2024, intc-2024, intc-2025  
**Retrieved sources:** None  
**Matched sources:** None

**Metrics:** source recall 0.000; source precision 0.000; numeric recall 0.000; fallback no.

**Evaluation error:** HTTPStatusError: Error response 429 while fetching https://api.mistral.ai/v1/chat/completions: {"object":"error","message":"Rate limit exceeded","type":"rate_limited","param":null,"code":"1300","raw_status_code":429}

### Q38: R&D Intensity Comparison (NVIDIA vs. Intel vs. Boeing) in 2025/2026

**Query:** Contrast the R&D intensity (R&D expense as a percentage of total consolidated revenue) of NVIDIA in FY2026 with Intel and Boeing in CY2025.

**Expected sources:** ba-2025, intc-2025, nvda-2026  
**Retrieved sources:** None  
**Matched sources:** None

**Metrics:** source recall 0.000; source precision 0.000; numeric recall 0.000; fallback no.

**Evaluation error:** HTTPStatusError: Error response 429 while fetching https://api.mistral.ai/v1/chat/completions: {"object":"error","message":"Rate limit exceeded","type":"rate_limited","param":null,"code":"1300","raw_status_code":429}

### Q39: Geographic Concentration Risks: Taiwan and Asia Exposure (NVIDIA vs. Intel)

**Query:** How do NVIDIA and Intel compare in their disclosures of geographic concentration risks in Asia (specifically Taiwan) for their silicon manufacturing?

**Expected sources:** intc-2025, nvda-2025, nvda-2026  
**Retrieved sources:** None  
**Matched sources:** None

**Metrics:** source recall 0.000; source precision 0.000; numeric recall 0.000; fallback no.

**Evaluation error:** HTTPStatusError: Error response 429 while fetching https://api.mistral.ai/v1/chat/completions: {"object":"error","message":"Rate limit exceeded","type":"rate_limited","param":null,"code":"1300","raw_status_code":429}

### Q40: Legal Proceedings Contingencies (JPMorgan Chase vs. Boeing) in 2025

**Query:** How do the litigation and legal contingency disclosure frameworks differ between JPMorgan Chase (a financial services firm) and Boeing (an industrial manufacturer) in their 2025 10-K filings?

**Expected sources:** ba-2025, jpm-2025  
**Retrieved sources:** None  
**Matched sources:** None

**Metrics:** source recall 0.000; source precision 0.000; numeric recall 0.000; fallback no.

**Evaluation error:** HTTPStatusError: Error response 429 while fetching https://api.mistral.ai/v1/chat/completions: {"object":"error","message":"Rate limit exceeded","type":"rate_limited","param":null,"code":"1300","raw_status_code":429}

### Q41: NVIDIA's Compute & Networking Segment Revenues (FY24–FY26)

**Query:** What were NVIDIA's segment revenues for the "Compute & Networking" segment across fiscal years 2024, 2025, and 2026?

**Expected sources:** nvda-2026  
**Retrieved sources:** None  
**Matched sources:** None

**Metrics:** source recall 0.000; source precision 0.000; numeric recall 0.000; fallback no.

**Evaluation error:** HTTPStatusError: Error response 429 while fetching https://api.mistral.ai/v1/chat/completions: {"object":"error","message":"Rate limit exceeded","type":"rate_limited","param":null,"code":"1300","raw_status_code":429}

### Q42: Boeing's BDS Segment Operating Losses in 2024

**Query:** What was the total operating loss for Boeing's Defense, Space & Security (BDS) segment in 2024, and what was the primary driver of this loss?

**Expected sources:** ba-2024  
**Retrieved sources:** None  
**Matched sources:** None

**Metrics:** source recall 0.000; source precision 0.000; numeric recall 0.000; fallback no.

**Evaluation error:** HTTPStatusError: Error response 429 while fetching https://api.mistral.ai/v1/chat/completions: {"object":"error","message":"Rate limit exceeded","type":"rate_limited","param":null,"code":"1300","raw_status_code":429}

### Q43: JPMorgan Chase's Unaudited Pro Forma First Republic Net Income Contribution (2023)

**Query:** According to JPMorgan Chase's pro forma financial disclosures, what was the net income contributed by First Republic Bank to JPM's consolidated results for the year ended December 31, 2023?

**Expected sources:** jpm-2024  
**Retrieved sources:** None  
**Matched sources:** None

**Metrics:** source recall 0.000; source precision 0.000; numeric recall 0.000; fallback no.

**Evaluation error:** HTTPStatusError: Error response 429 while fetching https://api.mistral.ai/v1/chat/completions: {"object":"error","message":"Rate limit exceeded","type":"rate_limited","param":null,"code":"1300","raw_status_code":429}

### Q44: NVIDIA's H20 Export Restriction Inventory Write-Down (FY 2026)

**Query:** What was the total charge recognized by NVIDIA in the first quarter of fiscal year 2026 due to export licensing requirements imposed on its H20 product, and what was the impact?

**Expected sources:** nvda-2026  
**Retrieved sources:** None  
**Matched sources:** None

**Metrics:** source recall 0.000; source precision 0.000; numeric recall 0.000; fallback no.

**Evaluation error:** HTTPStatusError: Error response 429 while fetching https://api.mistral.ai/v1/chat/completions: {"object":"error","message":"Rate limit exceeded","type":"rate_limited","param":null,"code":"1300","raw_status_code":429}

### Q45: Intel's Capital Investments Classified as Construction in Progress (2024–2025)

**Query:** What were Intel's capital investments classified as construction in progress as of December 28, 2024, and December 27, 2025? Why did they decrease?

**Expected sources:** intc-2025  
**Retrieved sources:** None  
**Matched sources:** None

**Metrics:** source recall 0.000; source precision 0.000; numeric recall 0.000; fallback no.

**Evaluation error:** HTTPStatusError: Error response 429 while fetching https://api.mistral.ai/v1/chat/completions: {"object":"error","message":"Rate limit exceeded","type":"rate_limited","param":null,"code":"1300","raw_status_code":429}

### Q46: Boeing's 737 MAX Customer Concessions Paid (2023–2024)

**Query:** What were the total concessions paid by Boeing to 737 MAX customers during the years ended December 31, 2024, and December 31, 2023?

**Expected sources:** ba-2024  
**Retrieved sources:** None  
**Matched sources:** None

**Metrics:** source recall 0.000; source precision 0.000; numeric recall 0.000; fallback no.

**Evaluation error:** HTTPStatusError: Error response 429 while fetching https://api.mistral.ai/v1/chat/completions: {"object":"error","message":"Rate limit exceeded","type":"rate_limited","param":null,"code":"1300","raw_status_code":429}

### Q47: Intel's Goodwill Reallocation and Write-down for Intel Foundry (Q1 2024)

**Query:** What was the non-cash goodwill impairment loss recognized by Intel for its "Intel Foundry" reporting unit in the first quarter of 2024, and why was it recorded?

**Expected sources:** intc-2024  
**Retrieved sources:** None  
**Matched sources:** None

**Metrics:** source recall 0.000; source precision 0.000; numeric recall 0.000; fallback no.

**Evaluation error:** HTTPStatusError: Error response 429 while fetching https://api.mistral.ai/v1/chat/completions: {"object":"error","message":"Rate limit exceeded","type":"rate_limited","param":null,"code":"1300","raw_status_code":429}

### Q48: NVIDIA's Amortization Expense of Intangible Assets (FY 2024–FY 2026)

**Query:** What was NVIDIA's amortization expense associated with intangible assets for fiscal years 2024, 2025, and 2026?

**Expected sources:** nvda-2026  
**Retrieved sources:** None  
**Matched sources:** None

**Metrics:** source recall 0.000; source precision 0.000; numeric recall 0.000; fallback no.

**Evaluation error:** HTTPStatusError: Error response 429 while fetching https://api.mistral.ai/v1/chat/completions: {"object":"error","message":"Rate limit exceeded","type":"rate_limited","param":null,"code":"1300","raw_status_code":429}

### Q49: Boeing's Program Accounting Quantity for the 777 Program (2023–2025)

**Query:** Track the program accounting quantities and undelivered units under firm orders for Boeing's 777/777X program from 2023 to 2025.

**Expected sources:** ba-2023, ba-2024, ba-2025  
**Retrieved sources:** None  
**Matched sources:** None

**Metrics:** source recall 0.000; source precision 0.000; numeric recall 0.000; fallback no.

**Evaluation error:** HTTPStatusError: Error response 429 while fetching https://api.mistral.ai/v1/chat/completions: {"object":"error","message":"Rate limit exceeded","type":"rate_limited","param":null,"code":"1300","raw_status_code":429}

### Q50: JPMorgan Chase's Purchase Money Note Issued to the FDIC

**Query:** What was the principal amount, interest rate, and maturity term of the Purchase Money Note issued by JPMorgan Chase to the FDIC in connection with the First Republic acquisition?

**Expected sources:** jpm-2024, jpm-2025  
**Retrieved sources:** None  
**Matched sources:** None

**Metrics:** source recall 0.000; source precision 0.000; numeric recall 0.000; fallback no.

**Evaluation error:** HTTPStatusError: Error response 429 while fetching https://api.mistral.ai/v1/chat/completions: {"object":"error","message":"Rate limit exceeded","type":"rate_limited","param":null,"code":"1300","raw_status_code":429}
