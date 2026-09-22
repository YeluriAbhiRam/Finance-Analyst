# Golden Evaluation Queries for RAG System (Finance RAG Project)

This document contains a curated, gold-standard evaluation dataset of **15 highly specific financial queries** compiled directly from the 2023, 2024, and 2025/2026 SEC Form 10-K filings of **NVIDIA, Intel, Boeing, and JPMorgan Chase**. 

This dataset has been chronologically aligned to cover **Calendar Years 2023, 2024, and 2025** across all four companies (factoring in NVIDIA's shifted fiscal calendar, where FY 2026 represents calendar year 2025). It also incorporates NVIDIA's Fiscal Year 2023 (calendar year 2022) data where applicable to maximize coverage of your expanded chunk index.

To ensure perfect Source Recall metrics during automated evaluation, the **Source Filings** in this dataset are strictly mapped to the exact metadata identifiers (e.g., `ba-` and `intc-`) present in your index files.

---

## Evaluation Dataset Structure

Each golden query is structured to evaluate specific capabilities of your RAG pipeline:
1. **Target Query**: Exact phrasing to present to your RAG pipeline.
2. **Evaluation Category**: 
   * *Simple Segment/Lookup*: Tests single-file precise chunk retrieval and factual accuracy.
   * *Multi-File/Temporal Synthesis*: Tests multi-document retrieval, sorting by chronological order, and trend analysis.
   * *Cross-Company/Structural Contrast*: Tests the pipeline's ability to pull from entirely different filing formats (e.g., banks vs. semiconductor manufacturers) and synthesize structural comparisons.
3. **Target Ground Truth Answer**: The exact grounded answer your pipeline should generate.
4. **Source Mapping**: The exact filings where the answer resides.

---

## Phase 1: Simple Segment & Lookup Queries
*These queries test your RAG pipeline's basic retrieval precision and its ability to extract exact numbers from complex tables or footnotes.*

### Q1: Boeing's 2023 Consolidated Performance
* **Query**: What was Boeing's total consolidated revenue and GAAP net loss attributable to shareholders in 2023?
* **Category**: Simple Segment/Lookup
* **Target Ground Truth Answer**: In the year ended December 31, 2023, Boeing reported consolidated revenues of **$77,794 million** and a GAAP net loss attributable to Boeing Shareholders of **$2,222 million** (or a diluted loss per share of $3.67).
* **Source Filings**: `ba-2023.pdf` (Item 7, Consolidated Results of Operations)

### Q2: Intel's RibbonFET and PowerVia Architectural Technologies
* **Query**: What are the two breakthrough transistor and power routing technologies introduced in Intel's 18A process node, and what does each do?
* **Category**: Simple Segment/Lookup
* **Target Ground Truth Answer**: Intel's 18A process node introduces two key architectural innovations:
  1. **RibbonFET**: Intel's implementation of a gate-all-around (GAA) transistor, designed to deliver faster transistor switching speeds and higher drive currents in a smaller footprint.
  2. **PowerVia**: An industry-first implementation of backside power delivery, designed to optimize signal transmission by eliminating the need for power routing on the front side of the wafer.
* **Source Filings**: `intc-2024.pdf` (Business/Manufacturing), `intc-2025.pdf` (Strategy/Process Technology)

### Q3: NVIDIA's Multi-Year Graphics Segment Performance
* **Query**: What were NVIDIA's total segment revenues for the "Graphics" segment across the fiscal years 2023, 2024, 2025, and 2026?
* **Category**: Simple Segment/Lookup (Footnote/Segment Information)
* **Target Ground Truth Answer**: NVIDIA's Graphics segment revenue was:
  * **Fiscal Year 2023**: $11,906 million
  * **Fiscal Year 2024**: $13,517 million
  * **Fiscal Year 2025**: $14,304 million
  * **Fiscal Year 2026**: $22,459 million
* **Source Filings**: `nvda-2023.pdf` (Note 17), `nvda-2024.pdf` (Note 17), `nvda-2025.pdf` (Note 16), `nvda-2026.pdf` (Note 16)

### Q4: JPMorgan Chase's 2025 Net Interest Income Drivers
* **Query**: What was JPMorgan Chase's total Net Interest Income (NII) in 2025, and what were the primary positive and negative drivers of its performance compared to 2024?
* **Category**: Simple Segment/Lookup
* **Target Ground Truth Answer**: In 2025, JPMorgan Chase reported Net Interest Income (NII) of **$95.4 billion** (representing a 3% increase compared to 2024). 
  * *Positive Drivers*: Driven by higher Markets NII, higher revolving balances in Card Services, higher wholesale deposit balances, and investment securities activity.
  * *Negative Drivers*: These gains were largely offset by deposit margin compression and the impact of lower interest rates.
* **Source Filings**: `jpm-2025.pdf` (MD&A - Firmwide Overview)

### Q5: NVIDIA's Mellanox Acquisition Compliance Issue in China
* **Query**: What was the preliminary finding published by China's antitrust regulators in September 2025 regarding NVIDIA's Mellanox acquisition?
* **Category**: Simple Segment/Lookup (Geopolitical Risk)
* **Target Ground Truth Answer**: On September 15, 2025, China's antitrust regulators published a preliminary finding stating that NVIDIA's compliance with U.S. export controls—which required the company to offer degraded/restricted products to the Chinese market—discriminated unfairly against customers in China and therefore violated the terms of China's regulatory approval of the Mellanox acquisition.
* **Source Filings**: `nvda-2026.pdf` (Item 1A - Risk Factors)

---

## Phase 2: Multi-File & Temporal Synthesis Queries
*These queries test your RAG pipeline's ability to sort historical timelines, track multi-year trends, and synthesize answers across separate files.*

### Q6: Boeing's Commercial Airplanes Revenue & Deliveries Trend (2023–2025)
* **Query**: Trace the trend in Boeing’s Commercial Airplanes (BCA) segment revenue and commercial jet deliveries from 2023 to 2025. What was the core reason for the drop in 2024 and the rebound in 2025?
* **Category**: Multi-File/Temporal Synthesis
* **Target Ground Truth Answer**: 
  * *BCA Segment Revenue*: **$33,901 million** in 2023 $\rightarrow$ **$22,861 million** in 2024 $\rightarrow$ **$41,494 million** in 2025.
  * *BCA Jet Deliveries*: **528 deliveries** in 2023 $\rightarrow$ **348 deliveries** in 2024 $\rightarrow$ **600 deliveries** in 2025.
  * *Core Driver of 2024 Drop*: Lower deliveries across all major programs combined with $443 million of customer compensation considerations related to the January 2024 grounding of the 737-9 MAX.
  * *Core Driver of 2025 Rebound*: A sharp ramp-up in deliveries across all programs and the complete absence of the prior year's 737-9 MAX grounding customer considerations.
* **Source Filings**: `ba-2023.pdf`, `ba-2024.pdf`, `ba-2025.pdf` (Item 7 - Results of Operations - Commercial Airplanes)

### Q7: Intel's R&D Spending and Operational Cutbacks (2023–2025)
* **Query**: How did Intel's Research and Development (R&D) spending evolve from 2023 to 2025? What operational drivers explained the significant spending shifts in 2025?
* **Category**: Multi-File/Temporal Synthesis
* **Target Ground Truth Answer**: Intel’s consolidated R&D spending was:\
  * **2023**: $16,046 million\
  * **2024**: $16,546 million\
  * **2025**: $13,774 million\
  * *Operational Drivers (2025 Cutback)*: The massive reduction in 2025 R&D spending (down by nearly $2.8 billion) was driven by aggressive headcount reductions under Intel's 2024 and 2025 Restructuring Plans, lower payroll-related expenditures, and broader operational efficiency/cost-reduction programs.
* **Source Filings**: `intc-2023.pdf`, `intc-2024.pdf`, `intc-2025.pdf` (Consolidated Statements of Operations & MD&A)

### Q8: The Financial Impact of Geopolitical Export Controls on NVIDIA's Chinese Data Center Market
* **Query**: How did U.S. export controls alter NVIDIA's Data Center revenue exposure in China from Fiscal Year 2023 to Fiscal Year 2026? What was the eventual competitive outcome?
* **Category**: Multi-File/Temporal Synthesis
* **Target Ground Truth Answer**: 
  * *FY 2023*: Sales to China represented **19%** of NVIDIA's total Data Center segment revenue.
  * *FY 2024*: Exposure dropped to **14%** following initial U.S. government licensing rules targeting A100/H100 chips.
  * *FY 2026*: Shifting and tighter performance-density restrictions on Blackwell architecture chips (including B200 and GB200 systems) meant NVIDIA was **effectively foreclosed** from competing in China's data center compute market.
  * *Outcome*: This foreclosure allowed Chinese domestic competitors to build larger local developer and customer ecosystems, challenging NVIDIA's global positioning.
* **Source Filings**: `nvda-2023.pdf` (Risk Factors), `nvda-2024.pdf` (Risk Factors), `nvda-2025.pdf` (Risk Factors), `nvda-2026.pdf` (Risk Factors / Foreclosure discussions)

### Q9: JPMorgan Chase's Asset Expansion and Balance Sheet Resiliency (2023–2025)
* **Query**: Track JPMorgan Chase’s period-end total assets, stockholders' equity, and total deposits across 2023, 2024, and 2025.
* **Category**: Multi-File/Temporal Synthesis
* **Target Ground Truth Answer**: 
  * **2023**: Total Assets: **$3.9 trillion**; Stockholders' Equity: **$327.9 billion**; Deposits: **$2.40 trillion** ($2,400.7 billion).
  * **2024**: Total Assets: **$4.0 trillion**; Stockholders' Equity: **$344.8 billion**; Deposits: **$2.41 trillion** ($2,406.0 billion).
  * **2025**: Total Assets: **$4.4 trillion**; Stockholders' Equity: **$362.4 billion**; Deposits: **$2.56 trillion** ($2,559.3 billion).
* **Source Filings**: `jpm-2023.pdf`, `jpm-2024.pdf`, `jpm-2025.pdf` (Item 7 - Selected Metrics / Balance Sheet Analysis)

### Q10: Intel's Consolidated Revenues vs. Intel Foundry Segment Losses (2023–2025)
* **Query**: Compare Intel's Consolidated Net Revenue against the Segment Operating Losses of the \"Intel Foundry\" business for the years 2023, 2024, and 2025.
* **Category**: Multi-File/Temporal Synthesis
* **Target Ground Truth Answer**: 
  * **2023**: Consolidated Net Revenue of **$54,228 million** vs. Intel Foundry Segment Operating Loss of **$7,083 million** (Operating loss rate of -38%).
  * **2024**: Consolidated Net Revenue of **$53,101 million** vs. Intel Foundry Segment Operating Loss of **$13,291 million** (Operating loss rate of -77%, heavily impacted by a $3.3B non-cash impairment of Intel 7 manufacturing assets).
  * **2025**: Consolidated Net Revenue of **$52,853 million** vs. Intel Foundry Segment Operating Loss of **$10,318 million** (Operating loss rate of -58%).
* **Source Filings**: `intc-2023.pdf`, `intc-2024.pdf`, `intc-2025.pdf` (Operating Segment Financials & Note 3)

---

## Phase 3: Cross-Company & Structural Contrast Queries
*These advanced queries evaluate your pipeline's ability to handle extreme structural diversity (e.g., matching a fabless hardware designer, a manufacturing-heavy foundry, an industrial aircraft company, and a massive investment bank).*

### Q11: Fabless vs. IDM 2.0 Semiconductor Business Models (NVIDIA vs. Intel)
* **Query**: Contrast how NVIDIA and Intel describe their core manufacturing strategies and supply chain dependencies in their respective 2025/2026 reports.
* **Category**: Cross-Company/Structural Contrast
* **Target Ground Truth Answer**: 
  * **NVIDIA** utilizes a strict **fabless manufacturing model**. It operates no manufacturing plants and is completely dependent on third-party silicon foundries (specifically TSMC) for wafer fabrication and advanced packaging. Its risks are concentrated in long manufacturing lead times, supply constraints, and geopolitical wafer concentration in Taiwan.
  * **Intel** operates under an **IDM 2.0 (Internal/External Foundry) model**. It is structurally disaggregating its business to act as both a product designer and an external contract semiconductor foundry (Intel Foundry). It plans to continue manufacturing the majority of its own products in its own global factories (Oregon, Arizona, Ireland, Israel) but maintains a defensive option to shift more advanced product lines to external foundries like TSMC if it fails to secure external contract volume for nodes like Intel 14A.
* **Source Filings**: `nvda-2025.pdf`, `nvda-2026.pdf` (Business Summary), `intc-2025.pdf` (Strategy & Manufacturing Footprint)

### Q12: Heavy Industrial Infrastructure CapEx vs. High-Tech AI R&D (Boeing vs. NVIDIA)
* **Query**: Contrast Boeing's total 2025 capital expenditures across all operating segments with NVIDIA's total R&D expenses for Fiscal Year 2026 (calendar year 2025). What does this illustrate about their capital structure?
* **Category**: Cross-Company/Structural Contrast
* **Target Ground Truth Answer**: 
  * **Boeing's 2025 CapEx**: Total capital expenditures were **$2,942 million** (split: $626M BCA, $373M Defense, $187M Global Services, and $1,756M centrally managed).
  * **NVIDIA's FY 2026 R&D Spending**: Total research and development expenses were **$18,497 million**.
  * *Capital Structure Insight*: Despite Boeing operating a massive physical aerospace assembly infrastructure, its annual capital footprint is heavily outscaled by NVIDIA's intangible R&D ecosystem. NVIDIA spent over **6.2 times as much on R&D alone** ($18.5B) in 2025 as Boeing spent on its entire global capital asset expenditures ($2.94B).
* **Source Filings**: `ba-2025.pdf` (Note 23 - Segment Data), `nvda-2026.pdf` (Consolidated Statements of Income)

### Q13: Anatomy of an Unfavorable Year: Drivers of Massive 2024 Net Losses (Intel vs. Boeing)
* **Query**: Both Intel and Boeing reported catastrophic net losses in their 2024 10-K filings. Compare and contrast the primary asset-level and operational \"unfavorable drivers\" that forced these losses.
* **Category**: Cross-Company/Structural Contrast
* **Target Ground Truth Answer**: 
  * **Intel (2024 Net Loss of $19,233 million)**: Heavily driven by **non-cash asset write-downs**. Intel recorded a **$3.3 billion** impairment and accelerated depreciation charge specifically targeting underutilized Intel 7 manufacturing assets, alongside heavy start-up costs for advanced node fabrication ramps and Gaudi AI inventory reserves.
  * **Boeing (2024 Net Loss of $11,817 million)**: Primarily driven by **program execution and contract losses**. It was forced to recognize **$4,079 million in reach-forward contract losses** on the commercial 777X and 767 programs, operational margin destruction from the IAM 751 union work stoppage, and $443 million in immediate concessions for 737-9 Max groundings.
* **Source Filings**: `intc-2024.pdf` (MD&A - Operating Segment Analysis), `ba-2024.pdf` (GAAP Net Loss & Segment Loss Analysis)

### Q14: Artificial Intelligence as an Operational Opportunity vs. Operational Risk (Intel vs. JPMorgan Chase)
* **Query**: How do Intel and JPMorgan Chase differ in their 2025 disclosures regarding the impact of Artificial Intelligence (AI) on their corporate stability?
* **Category**: Cross-Company/Structural Contrast
* **Target Ground Truth Answer**: 
  * **Intel** frames AI as its primary **strategic opportunity and demand engine**. AI is depicted as the core growth catalyst for its disaggregated x86 architecture, advanced packaging business (2D/3D chip stacking), and silicon wafer contract volume.
  * **JPMorgan Chase** frames AI primarily as an **operational and security risk factor**. While the bank utilizes machine learning, its 10-K risk factors emphasize AI as an operational threat that increases the sophistication of cybersecurity breaches, exacerbates payment and transaction processing fraud, and introduces intense competitive pressures from non-traditional tech firms.
* **Source Filings**: `intc-2025.pdf` (Our Strategy), `jpm-2025.pdf` (Item 1A - Risk Factors)

### Q15: Industry Scale Comparison: Net Income vs. Net Loss in 2024 (JPMorgan Chase vs. Intel)
* **Query**: Contrast JPMorgan Chase's total consolidated GAAP net income with Intel's consolidated GAAP net loss for the year 2024.
* **Category**: Cross-Company/Structural Contrast
* **Target Ground Truth Answer**: 
  * **JPMorgan Chase (2024 Net Income)**: Reported GAAP net income of **$58,471 million** ($58.47 billion).
  * **Intel (2024 Net Loss)**: Reported a consolidated GAAP net loss of **$19,233 million** ($19.23 billion) (or a loss of $18,756 million attributable to Intel shareholders).
  * *Scale Insight*: JPMorgan Chase's profits in a single calendar year ($58.47B) were more than **three times the size** of Intel's entire historic transformational net loss ($19.23B) during its 2024 factory restructuring year.
* **Source Filings**: `jpm-2024.pdf` (Consolidated Statement of Cash Flows / Net Income), `intc-2024.pdf` (Consolidated Statement of Operations)
