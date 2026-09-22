# Golden Evaluation Queries for RAG System - Version 3 (Finance RAG Project)

This document contains a robust, expanded, and highly diversified evaluation dataset of **50 golden queries** compiled directly from the 2023, 2024, and 2025/2026 SEC Form 10-K filings of **NVIDIA, Intel, Boeing, and JPMorgan Chase**.

With 50 queries, this dataset provides a statistically significant baseline (each query represents **2.0%** of the overall benchmark, down from **6.7%** in the 15-query set). This minimizes the impact of non-deterministic RAG noise (such as LLM temperature fluctuations or floating-point variations in similarity scoring) and allows you to reliably benchmark incremental pipeline improvements.

---

## Dataset Distribution Matrix

To evaluate every dimension of your RAG pipeline, the 50 queries are systematically balanced across:

### 1. By Company (10 Chunks per Ticker + 10 Cross-Company Comparisons)
*   **NVIDIA (NVDA)**: 10 Queries (FY 2023–2026)
*   **Intel (INTC / INTL)**: 10 Queries (CY 2023–2025)
*   **Boeing (BA)**: 10 Queries (CY 2023–2025)
*   **JPMorgan Chase (JPM)**: 10 Queries (CY 2023–2025)
*   **Cross-Company/Structural Contrast**: 10 Queries

### 2. By Filing Section
*   **Financial Notes & Disclosures (Item 8 / Footnotes)**: Tests complex tabular structures, horizontal/vertical row matching, and footnote-level precision.
*   **Management’s Discussion and Analysis (MD&A / Item 7)**: Tests narrative extraction of corporate decisions, trends, cost-cutting drivers, and operational trajectory.
*   **Business & Risk Factors (Item 1 / 1A)**: Tests geopolitical risks, regulatory compliance, product roadmap bottlenecks, and supply chain dependencies.

### 3. By Query Complexity & Type
*   **Simple Segment / Precise Factoid Lookup**: Evaluates single-file precise sparse (BM25) extraction of unique terminology and numbers.
*   **Horizontal Temporal Synthesis (Multi-File)**: Evaluates chronological sorting, multi-document retrieval, and trend tracking.
*   **Cross-Company Structural Contrast**: Evaluates the system's ability to bridge semantic gaps between completely different corporate frameworks and synthesize comparative tables.

---

## Phase 1: Simple Segment & Lookup Queries
*These queries evaluate your RAG pipeline's basic retrieval precision and its ability to extract exact numbers and terms from specific footnotes or paragraphs.*

### Q1: Boeing's 2023 Consolidated Performance
*   **Query**: What was Boeing's total consolidated revenue and GAAP net loss attributable to shareholders in 2023?
*   **Category**: Simple Segment/Lookup
*   **Target Ground Truth Answer**: In the year ended December 31, 2023, Boeing reported consolidated revenues of **$77,794 million** and a GAAP net loss attributable to Boeing Shareholders of **$2,222 million** (or a diluted loss per share of $3.67).
*   **Source Filings**: `boeing-2023.pdf` / `ba-2023.htm` (Item 7, Consolidated Results of Operations)

### Q2: Intel's RibbonFET and PowerVia Architectural Technologies
*   **Query**: What are the two breakthrough transistor and power routing technologies introduced in Intel's 18A/20A process nodes, and what does each do?
*   **Category**: Simple Segment/Lookup
*   **Target Ground Truth Answer**: Intel's process nodes introduce two key architectural innovations:
    1.  **RibbonFET**: Intel's implementation of a gate-all-around (GAA) transistor, designed to deliver faster transistor switching speeds while achieving the same drive current as multiple fins in a smaller footprint.
    2.  **PowerVia**: An industry-first implementation of backside power delivery, designed to optimize signal transmission by eliminating the need for power routing on the front side of the wafer.
*   **Source Filings**: `intl-2024.pdf` / `intc-2024.htm` (MD&A - Process/Packaging Competitiveness), `intl-2025.pdf` / `intc-2025.htm` (Strategy/Process Technology)

### Q3: JPMorgan Chase's 2025 Net Interest Income Drivers
*   **Query**: What was JPMorgan Chase's total Net Interest Income (NII) in 2025, and what were the primary positive and negative drivers of its performance compared to 2024?
*   **Category**: Simple Segment/Lookup
*   **Target Ground Truth Answer**: In 2025, JPMorgan Chase reported Net Interest Income (NII) of **$95.4 billion** (representing a 3% increase compared to 2024).
    *   *Positive Drivers*: Higher Markets NII, higher revolving balances in Card Services, higher wholesale deposit balances, and investment securities activity.
    *   *Negative Drivers*: Largely offset by deposit margin compression and the impact of lower interest rates.
*   **Source Filings**: `jpm-2025.pdf` / `jpm-2025.htm` (MD&A - Firmwide Overview)

### Q4: NVIDIA's Mellanox Acquisition Compliance Issue in China
*   **Query**: What was the preliminary finding published by China's antitrust regulators in September 2025 regarding NVIDIA's Mellanox acquisition?
*   **Category**: Simple Segment/Lookup
*   **Target Ground Truth Answer**: On September 15, 2025, China's antitrust regulators published a preliminary finding stating that NVIDIA's compliance with U.S. export controls—which required the company to offer degraded/restricted products to the Chinese market—discriminated unfairly against customers in China and therefore violated the terms of China's regulatory approval of the Mellanox acquisition.
*   **Source Filings**: `nvda-2026.pdf` / `nvda-2026.htm` (Item 1A - Risk Factors)

### Q5: NVIDIA's Gross Margin Impact from Low-Yielding Material
*   **Query**: Which specific architecture caused a negative impact on NVIDIA's gross margins in the second quarter of fiscal year 2025 due to low-yielding material?
*   **Category**: Simple Segment/Lookup
*   **Target Ground Truth Answer**: NVIDIA's gross margins in the second quarter of fiscal year 2025 were negatively impacted by inventory provisions for low-yielding **Blackwell** material.
*   **Source Filings**: `nvda-2025.pdf` / `nvda-2025.htm` (Item 1A - Risk Factors / Product Transitions)

### Q6: Intel's 2024 Non-Cash Asset Impairment for Intel 7
*   **Query**: What was the size of the non-cash asset impairment charge recognized by Intel in the third quarter of 2024, and which manufacturing process node did it primarily target?
*   **Category**: Simple Segment/Lookup
*   **Target Ground Truth Answer**: Intel recognized a **$3.3 billion** charge (substantially all recorded in cost of sales) in 2024 (specifically during Q3 2024), representing non-cash impairments and accelerated depreciation of manufacturing assets, a substantial majority of which related to its **Intel 7 process node**.
*   **Source Filings**: `intl-2024.pdf` / `intc-2024.htm` (MD&A - Consolidated Gross Margin / Note 11)

### Q7: Boeing's T-7A Red Hawk 2024 Reach-Forward Losses
*   **Query**: What was the total reach-forward loss recorded by Boeing on the T-7A Red Hawk program in 2024, and what was the main cost driver?
*   **Category**: Simple Segment/Lookup
*   **Target Ground Truth Answer**: In 2024, Boeing recorded a reach-forward loss of **$1,770 million** on the T-7A Red Hawk program, primarily driven by **projected increases in supplier cost estimates** related to future production lots.
*   **Source Filings**: `boeing-2024.pdf` / `ba-2024.htm` (Item 7 - Results of Operations - BDS / Note 14)

### Q8: JPMorgan's Acquisition of First Republic Bargain Purchase Gain
*   **Query**: What was the final bargain purchase gain recognized by JPMorgan Chase for the First Republic Bank acquisition, and how much did it change from the preliminary estimate?
*   **Category**: Simple Segment/Lookup
*   **Target Ground Truth Answer**: The final bargain purchase gain recognized was **$2,878 million** (or $2.9 billion rounded). This reflects adjustments made during the one-year measurement period of **$103 million** in 2024 and **$63 million** in 2023 added to the preliminary estimated bargain purchase gain of **$2.7 billion** ($2,712 million).
*   **Source Filings**: `jpm-2024.pdf` / `jpm-2024.htm` (Note 34 - Business combinations), `jpm-2025.pdf` / `jpm-2025.htm` (Note 34)

### Q9: NVIDIA's Useful Life Accounting Estimate Change in FY24
*   **Query**: What was the estimated dollar benefit to NVIDIA's fiscal year 2024 operating income resulting from the change in the useful lives of its server and network equipment in February 2023?
*   **Category**: Simple Segment/Lookup
*   **Target Ground Truth Answer**: The change in the estimated useful lives of server, storage, and network equipment (increased from 3 years to a range of 4 to 5 years) and assembly and test equipment (from 5 years to 7 years) was estimated to increase fiscal year 2024 operating income by **$133 million** as a result of reduced depreciation expense.
*   **Source Filings**: `nvda-2023.pdf` / `nvda-2023.htm` (Note 1 - Summary of Significant Accounting Policies)

### Q10: Intel's Apollo Fab 34 Liquidated Damages Clause
*   **Query**: What is the maximum total amount of delay-related liquidated damages Intel could be required to pay Apollo regarding the construction of Fab 34 in Ireland, and when do these damages begin?
*   **Category**: Simple Segment/Lookup
*   **Target Ground Truth Answer**: Intel could be required to pay delay-related liquidated damages to Apollo starting in **2026**, not to exceed **$1.1 billion** in total, if it fails to substantially complete construction of Fab 34 in accordance with contractual timelines.
*   **Source Filings**: `intl-2025.pdf` / `intc-2025.htm` (Note Segment Data / Ireland SCIP)

### Q11: Boeing's KC-46A Tanker 2024 Reach-Forward Losses
*   **Query**: What was the total reach-forward loss recognized by Boeing on the KC-46A Tanker program in 2024, and how much of this loss was recorded in the fourth quarter?
*   **Category**: Simple Segment/Lookup
*   **Target Ground Truth Answer**: In 2024, Boeing recorded a reach-forward loss of **$2,002 million** on the KC-46A Tanker program, which included a **$822 million** earnings charge recorded in the fourth quarter of 2024.
*   **Source Filings**: `boeing-2024.pdf` / `ba-2024.htm` (Note 14 - KC-46A Tanker)

### Q12: JPMorgan's FDIC Settlement Gain in Q1 2025
*   **Query**: What was the net gain recorded by JPMorgan Chase in the first quarter of 2025 resulting from its settlement agreement with the FDIC regarding outstanding First Republic acquisition items?
*   **Category**: Simple Segment/Lookup
*   **Target Ground Truth Answer**: JPMorgan Chase recognized a gain of **$588 million** in other income in the first quarter of 2025. This followed an agreement on January 17, 2025, and a payment of **$609 million** to the FDIC on January 31, 2025, which reduced its additional payable to the FDIC.
*   **Source Filings**: `jpm-2025.pdf` / `jpm-2025.htm` (Note 34 - Business combinations)

### Q13: NVIDIA's Goodwill Allocation Across Reporting Units in FY25
*   **Query**: What was the total goodwill allocated to NVIDIA's "Compute & Networking" reporting unit as of January 26, 2025?
*   **Category**: Simple Segment/Lookup
*   **Target Ground Truth Answer**: As of January 26, 2025, the goodwill allocated to the Compute & Networking reporting unit was **$4.8 billion** ($4,830 million), out of a total company goodwill of $5.2 billion.
*   **Source Filings**: `nvda-2025.pdf` / `nvda-2025.htm` (Note 5 - Goodwill)

### Q14: Intel's Mobileye Goodwill Impairment in 2024
*   **Query**: What was the non-cash goodwill impairment charge recognized by Intel in 2024 for its Mobileye reporting unit, and what is its remaining recorded goodwill?
*   **Category**: Simple Segment/Lookup
*   **Target Ground Truth Answer**: In Q3 2024, Intel recorded a non-cash goodwill impairment charge of **$2.6 billion** ($2,613 million) for the Mobileye reporting unit, leaving it with a remaining goodwill balance of **$8.3 billion** ($8,306 million) as of December 28, 2024.
*   **Source Filings**: `intl-2024.pdf` / `intc-2024.htm` (Note 11 - Goodwill)

### Q15: Boeing's Digital Aviation Solutions Divestiture Gain in 2025
*   **Query**: What was the primary driver of the increase in Boeing Global Services (BGS) earnings from operations in 2025?
*   **Category**: Simple Segment/Lookup
*   **Target Ground Truth Answer**: The increase in BGS segment earnings in 2025 was primarily driven by a **gain on the Digital Aviation Solutions Divestiture** (which increased BGS operating earnings to $9,856 million).
*   **Source Filings**: `boeing-2025.pdf` / `ba-2025.htm` (MD&A - BCA/BDS/BGS Segment Results)

---

## Phase 2: Multi-File & Temporal Synthesis Queries
*These queries evaluate your RAG pipeline's ability to sort historical timelines, track multi-year trends, and synthesize answers across separate files.*

### Q16: NVIDIA's Multi-Year Graphics Segment Performance
*   **Query**: What were NVIDIA's total segment revenues for the "Graphics" segment across the fiscal years 2023, 2024, 2025, and 2026?
*   **Category**: Multi-File/Temporal Synthesis
*   **Target Ground Truth Answer**: NVIDIA's Graphics segment revenue was:
    *   **Fiscal Year 2023**: $11,906 million
    *   **Fiscal Year 2024**: $13,517 million
    *   **Fiscal Year 2025**: $14,304 million
    *   **Fiscal Year 2026**: $22,459 million
*   **Source Filings**: `nvda-2024.pdf` / `nvda-2024.htm` (Note 16), `nvda-2025.pdf` / `nvda-2025.htm` (Note 16), `nvda-2026.pdf` / `nvda-2026.htm` (Note 16)

### Q17: Boeing's Commercial Airplanes Revenue & Deliveries Trend (2023–2025)
*   **Query**: Trace the trend in Boeing’s Commercial Airplanes (BCA) segment revenue and commercial jet deliveries from 2023 to 2025. What was the core reason for the drop in 2024 and the rebound in 2025?
*   **Category**: Multi-File/Temporal Synthesis
*   **Target Ground Truth Answer**:
    *   *BCA Segment Revenue*: **$33,901 million** in 2023 $ightarrow$ **$22,861 million** in 2024 $ightarrow$ **$41,494 million** in 2025.
    *   *BCA Jet Deliveries*: **528 deliveries** in 2023 $ightarrow$ **348 deliveries** in 2024 $ightarrow$ **600 deliveries** in 2025.
    *   *Core Driver of 2024 Drop*: Lower deliveries across all major programs combined with $443 million of customer compensation considerations related to the January 2024 grounding of the 737-9 MAX.
    *   *Core Driver of 2025 Rebound*: A sharp ramp-up in deliveries across all programs and the complete absence of the prior year's 737-9 MAX grounding customer considerations.
*   **Source Filings**: `boeing-2023.pdf`, `boeing-2024.pdf`, `boeing-2025.pdf` / `ba-2025.htm` (Item 7 - Results of Operations - Commercial Airplanes)

### Q18: Intel's R&D Spending and Operational Cutbacks (2023–2025)
*   **Query**: How did Intel's Research and Development (R&D) spending evolve from 2023 to 2025? What operational drivers explained the significant spending shifts in 2025?
*   **Category**: Multi-File/Temporal Synthesis
*   **Target Ground Truth Answer**: Intel’s consolidated R&D spending was:
    *   **2023**: $16,046 million
    *   **2024**: $16,546 million
    *   **2025**: $13,774 million
    *   *Operational Drivers (2025 Cutback)*: The massive reduction in 2025 R&D spending (down by nearly $2.8 billion) was driven by aggressive headcount reductions under Intel's 2024 and 2025 Restructuring Plans (including a 15% workforce reduction), lower payroll-related expenditures, and broader operational efficiency/cost-reduction programs.
*   **Source Filings**: `intl-2023.pdf`, `intl-2024.pdf`, `intl-2025.pdf` / `intc-2025.htm` (Consolidated Statements of Operations & MD&A)

### Q19: The Financial Impact of Geopolitical Export Controls on NVIDIA's Chinese Data Center Market
*   **Query**: How did U.S. export controls alter NVIDIA's Data Center revenue exposure in China from Fiscal Year 2023 to Fiscal Year 2026? What was the eventual competitive outcome?
*   **Category**: Multi-File/Temporal Synthesis
*   **Target Ground Truth Answer**:
    *   *FY 2023*: Sales to China represented **19%** of NVIDIA's total Data Center segment revenue.
    *   *FY 2024*: Exposure dropped to **14%** following initial U.S. government licensing rules targeting A100/H100 chips.
    *   *FY 2026*: Shifting and tighter performance-density restrictions on Blackwell architecture chips (including B200 and GB200 systems) meant NVIDIA was **effectively foreclosed** from competing in China's data center compute market.
    *   *Outcome*: This foreclosure allowed Chinese domestic competitors to build larger local developer and customer ecosystems, challenging NVIDIA's global positioning.
*   **Source Filings**: `nvda-2024.pdf` (Risk Factors), `nvda-2025.pdf` (Risk Factors), `nvda-2026.pdf` / `nvda-2026.htm` (Risk Factors / Foreclosure discussions)

### Q20: JPMorgan Chase's Asset Expansion and Balance Sheet Resiliency (2023–2025)
*   **Query**: Track JPMorgan Chase’s period-end total assets, stockholders' equity, and total deposits across 2023, 2024, and 2025.
*   **Category**: Multi-File/Temporal Synthesis
*   **Target Ground Truth Answer**:
    *   **2023**: Total Assets: **$3.9 trillion** ($3,875,393 million); Stockholders' Equity: **$327.9 billion** ($327,878 million); Deposits: **$2.40 trillion** ($2,400,749 million).
    *   **2024**: Total Assets: **$4.0 trillion** ($4,008,610 million); Stockholders' Equity: **$344.8 billion** ($344,834 million); Deposits: **$2.41 trillion** ($2,406,036 million).
    *   **2025**: Total Assets: **$4.4 trillion** ($4,364,557 million); Stockholders' Equity: **$362.4 billion** ($362,382 million); Deposits: **$2.56 trillion** ($2,559,271 million).
*   **Source Filings**: `jpm-2023_chunks.md`, `jpm-2024.pdf`, `jpm-2025.pdf` (Item 7 - Selected Metrics / Balance Sheet Analysis)

### Q21: Intel's Consolidated Revenues vs. Intel Foundry Segment Losses (2023–2025)
*   **Query**: Compare Intel's Consolidated Net Revenue against the Segment Operating Losses of the "Intel Foundry" business for the years 2023, 2024, and 2025.
*   **Category**: Multi-File/Temporal Synthesis
*   **Target Ground Truth Answer**:
    *   **2023**: Consolidated Net Revenue of **$54,228 million** vs. Intel Foundry Segment Operating Loss of **$7,083 million** (Operating loss rate of -38%).
    *   **2024**: Consolidated Net Revenue of **$53,101 million** vs. Intel Foundry Segment Operating Loss of **$13,291 million** (Operating loss rate of -77%, heavily impacted by a $3.3B non-cash impairment of Intel 7 manufacturing assets).
    *   **2025**: Consolidated Net Revenue of **$52,853 million** vs. Intel Foundry Segment Operating Loss of **$10,318 million** (Operating loss rate of -58%).
*   **Source Filings**: `intl-2023.pdf`, `intl-2024.pdf`, `intl-2025.pdf` / `intc-2025.htm` (Operating Segment Financials & Note 3)

### Q22: Boeing's Multi-Year Reach-Forward Losses on the VC-25B Program
*   **Query**: Trace the reach-forward loss adjustments made by Boeing on the VC-25B Presidential Aircraft program across the years 2023, 2024, and 2025.
*   **Category**: Multi-File/Temporal Synthesis
*   **Target Ground Truth Answer**:
    *   **2023**: Boeing increased the reach-forward loss on the VC-25B contract by **$482 million**.
    *   **2024**: Boeing increased the reach-forward loss on the contract by **$379 million** (primarily driven by higher than anticipated costs due to wiring and other structural requirements).
    *   **2025**: Boeing increased the reach-forward loss on the contract by **$60 million** (primarily driven by increases in supplier costs).
*   **Source Filings**: `boeing-2023.pdf`, `boeing-2024.pdf`, `boeing-2025.pdf` / `ba-2025.htm` (Item 8 - Note 14 / Note 15)

### Q23: Intel's Segment Revenue Trend for Client Computing (CCG) vs. DCAI (2023–2025)
*   **Query**: Trace the segment revenue trends for Intel's Client Computing Group (CCG) and Data Center and AI (DCAI) segments from 2023 to 2025.
*   **Category**: Multi-File/Temporal Synthesis
*   **Target Ground Truth Answer**:
    *   **CCG Revenue**: **$32,305 million** in 2023 $ightarrow$ **$33,346 million** in 2024 $ightarrow$ **$32,228 million** in 2025.
    *   **DCAI Revenue**: **$15,980 million** in 2023 $ightarrow$ **$16,125 million** in 2024 $ightarrow$ **$16,919 million** in 2025.
*   **Source Filings**: `intl-2023.pdf`, `intl-2024.pdf`, `intl-2025.pdf` / `intc-2025.htm` (MD&A - Operating Segment Financials / Note 3)

### Q24: Boeing's R&D Spending Trajectory (2023–2025)
*   **Query**: Trace Boeing's total Research and Development (R&D) expense from 2023 to 2025. What segment drove the shifts?
*   **Category**: Multi-File/Temporal Synthesis
*   **Target Ground Truth Answer**: Boeing's total R&D expense was:
    *   **2023**: $2,036 million (with BCA R&D at $2,036 million).
    *   **2024**: $2,386 million (increase driven by BCA programs).
    *   **2025**: $2,202 million (decrease driven by lower research and development costs at BCA).
*   **Source Filings**: `boeing-2023.pdf`, `boeing-2024.pdf`, `boeing-2025.pdf` / `ba-2025.htm` (Consolidated Results of Operations / BCA segment)

### Q25: NVIDIA's Gross Margin Trajectory (FY 2024–FY 2026)
*   **Query**: Track the gross margin percentage of NVIDIA across the fiscal years 2024, 2025, and 2026.
*   **Category**: Multi-File/Temporal Synthesis
*   **Target Ground Truth Answer**: NVIDIA's gross margin was:
    *   **FY 2024**: 72.7%
    *   **FY 2025**: 75.3%
    *   **FY 2026**: 76.2%
*   **Source Filings**: `nvda-2024.pdf`, `nvda-2025.pdf`, `nvda-2026.pdf` (Consolidated Statements of Income)

### Q26: JPMorgan Chase's Consolidated GAAP Net Income Trend (2023–2025)
*   **Query**: What was JPMorgan Chase's consolidated GAAP net income in 2023, 2024, and 2025?
*   **Category**: Multi-File/Temporal Synthesis
*   **Target Ground Truth Answer**: JPMorgan Chase's net income was:
    *   **2023**: $49,552 million
    *   **2024**: $58,471 million (up 18%)
    *   **2025**: $62,120 million (up 6%)
*   **Source Filings**: `jpm-2023_chunks.md`, `jpm-2024.pdf`, `jpm-2025.pdf` (Statements of Income)

### Q27: Intel's Consolidated Gross Profit Trend (2023–2025)
*   **Query**: Trace the trend of Intel's consolidated gross profit from 2023 to 2025.
*   **Category**: Multi-File/Temporal Synthesis
*   **Target Ground Truth Answer**: Intel's consolidated gross profit was:
    *   **2023**: $21.7 billion (40.0% of revenue)
    *   **2024**: $17.3 billion (32.7% of revenue, down 20% due to $3.3B Intel 7 asset impairments)
    *   **2025**: $18.4 billion (34.8% of revenue, up 6% as asset impairments declined to $950M)
*   **Source Filings**: `intl-2023.pdf`, `intl-2024.pdf`, `intl-2025.pdf` / `intc-2025.htm` (MD&A - Consolidated Gross Profit / Note 3)

### Q28: Boeing's Total Backlog Value and Distribution (2023–2025)
*   **Query**: Trace Boeing's year-end total backlog value and the portion allocated to Commercial Airplanes (BCA) from 2023 to 2025.
*   **Category**: Multi-File/Temporal Synthesis
*   **Target Ground Truth Answer**:
    *   **2023**: Total Backlog: **$520,195 million** (BCA: **$440,507 million**).
    *   **2024**: Total Backlog: **$521,336 million** (BCA: **$435,175 million**).
    *   **2025**: Total Backlog: **$525,410 million** (BCA: **$438,205 million**).
*   **Source Filings**: `boeing-2023.pdf`, `boeing-2024.pdf`, `boeing-2025.pdf` (MD&A - Backlog)

### Q29: JPMorgan Chase's Allowance for Credit Losses (2023–2025)
*   **Query**: What was JPMorgan Chase's period-end allowance for credit losses across 2023, 2024, and 2025?
*   **Category**: Multi-File/Temporal Synthesis
*   **Target Ground Truth Answer**:
    *   **2023**: $15.8 billion
    *   **2024**: $16.8 billion
    *   **2025**: $17.6 billion
*   **Source Filings**: `jpm-2023_chunks.md`, `jpm-2024.pdf`, `jpm-2025.pdf` (Consolidated Balance Sheets)

### Q30: NVIDIA's Capital Expenditures and Land Additions (FY 2024–FY 2026)
*   **Query**: Track NVIDIA's total purchases of property and equipment (CapEx) across fiscal years 2024, 2025, and 2026.
*   **Category**: Multi-File/Temporal Synthesis
*   **Target Ground Truth Answer**: NVIDIA's purchases of property and equipment were:
    *   **FY 2024**: $1,053 million
    *   **FY 2025**: $1,280 million
    *   **FY 2026**: $2,845 million
*   **Source Filings**: `nvda-2024.pdf`, `nvda-2025.pdf`, `nvda-2026.pdf` (Consolidated Statements of Cash Flows)

---

## Phase 3: Cross-Company & Structural Contrast Queries
*These advanced queries evaluate your pipeline's ability to handle extreme structural diversity (e.g., matching a fabless hardware designer, a manufacturing-heavy foundry, an industrial aircraft company, and a massive investment bank).*

### Q31: Fabless vs. IDM 2.0 Semiconductor Business Models (NVIDIA vs. Intel)
*   **Query**: Contrast how NVIDIA and Intel describe their core manufacturing strategies and supply chain dependencies in their respective 2025/2026 reports.
*   **Category**: Cross-Company/Structural Contrast
*   **Target Ground Truth Answer**:
    *   **NVIDIA** utilizes a strict **fabless manufacturing model**. It operates no manufacturing plants and is completely dependent on third-party silicon foundries (specifically TSMC) for wafer fabrication and advanced packaging. Its risks are concentrated in long manufacturing lead times, supply constraints, and geopolitical wafer concentration in Taiwan.
    *   **Intel** operates under an **IDM 2.0 (Internal/External Foundry) model**. It is structurally disaggregating its business to act as both a product designer and an external contract semiconductor foundry (Intel Foundry). It plans to continue manufacturing the majority of its own products in its own global factories (Oregon, Arizona, Ireland, Israel) but maintains defensive options to shift more advanced product lines to external foundries like TSMC if it fails to secure external contract volume for nodes like Intel 14A.
*   **Source Filings**: `nvda-2025.pdf` / `nvda-2026.pdf` (Business Summary), `intl-2025.pdf` / `intc-2025.htm` (Strategy & Manufacturing Footprint / Note 3)

### Q32: Heavy Industrial Infrastructure CapEx vs. High-Tech AI R&D (Boeing vs. NVIDIA)
*   **Query**: Contrast Boeing's total 2025 capital expenditures across all operating segments with NVIDIA's total R&D expenses for Fiscal Year 2026 (calendar year 2025). What does this illustrate about their capital structure?
*   **Category**: Cross-Company/Structural Contrast
*   **Target Ground Truth Answer**:
    *   **Boeing's 2025 CapEx**: Total capital expenditures were **$2,942 million** (split: $626M BCA, $373M Defense, $187M Global Services, and $1,756M centrally managed).
    *   **NVIDIA's FY 2026 R&D Spending**: Total research and development expenses were **$18,497 million**.
    *   *Capital Structure Insight*: Despite Boeing operating a massive physical aerospace assembly infrastructure, its annual capital footprint is heavily outscaled by NVIDIA's intangible R&D ecosystem. NVIDIA spent over **6.2 times as much on R&D alone** ($18.5B) in 2025 as Boeing spent on its entire global capital asset expenditures ($2.94B).
*   **Source Filings**: `boeing-2025.pdf` (Note 23 - Segment Data), `nvda-2026.pdf` (Consolidated Statements of Income)

### Q33: Anatomy of an Unfavorable Year: Drivers of Massive 2024 Net Losses (Intel vs. Boeing)
*   **Query**: Both Intel and Boeing reported catastrophic net losses in their 2024 10-K filings. Compare and contrast the primary asset-level and operational "unfavorable drivers" that forced these losses.
*   **Category**: Cross-Company/Structural Contrast
*   **Target Ground Truth Answer**:
    *   **Intel (2024 Net Loss of $19,233 million)**: Heavily driven by **non-cash asset write-downs**. Intel recorded a **$3.3 billion** impairment and accelerated depreciation charge specifically targeting underutilized Intel 7 manufacturing assets, alongside $3.1 billion of non-cash charges associated with the impairment of goodwill (Mobileye reporting unit) and $9.9 billion of valuation allowances on net deferred tax assets.
    *   **Boeing (2024 Net Loss of $11,817 million)**: Primarily driven by **program execution and contract losses**. It was forced to recognize **$4,079 million in reach-forward contract losses** on the commercial 777X and 767 programs, BDS fixed-price development program losses of **$5,013 million** (KC-46A, T-7A, Commercial Crew, etc.), operational margin destruction from the IAM 751 union work stoppage, and $443 million in immediate concessions for 737-9 Max groundings.
*   **Source Filings**: `intl-2024.pdf` (MD&A - Operating Segment Analysis), `boeing-2024.pdf` (GAAP Net Loss & Segment Loss Analysis)

### Q34: Artificial Intelligence as an Operational Opportunity vs. Operational Risk (Intel vs. JPMorgan Chase)
*   **Query**: How do Intel and JPMorgan Chase differ in their 2025 disclosures regarding the impact of Artificial Intelligence (AI) on their corporate stability?
*   **Category**: Cross-Company/Structural Contrast
*   **Target Ground Truth Answer**:
    *   **Intel** frames AI as its primary **strategic opportunity and demand engine**. AI is depicted as the core growth catalyst for its disaggregated x86 architecture, advanced packaging business (2D/3D chip stacking), and silicon wafer contract volume.
    *   **JPMorgan Chase** frames AI primarily as an **operational and security risk factor**. While the bank utilizes machine learning, its 10-K risk factors emphasize AI as an operational threat that increases the sophistication of cybersecurity breaches, exacerbates payment and transaction processing fraud, and introduces intense competitive pressures from non-traditional tech firms.
*   **Source Filings**: `intl-2025.pdf` (Our Strategy), `jpm-2025.pdf` / `jpm-2025.htm` (Item 1A - Risk Factors)

### Q35: Industry Scale Comparison: Net Income vs. Net Loss in 2024 (JPMorgan Chase vs. Intel)
*   **Query**: Contrast JPMorgan Chase's total consolidated GAAP net income with Intel's consolidated GAAP net loss for the year 2024.
*   **Category**: Cross-Company/Structural Contrast
*   **Target Ground Truth Answer**:
    *   **JPMorgan Chase (2024 Net Income)**: Reported GAAP net income of **$58,471 million** ($58.47 billion).
    *   **Intel (2024 Net Loss)**: Reported a consolidated GAAP net loss of **$19,233 million** ($19.23 billion) (or a loss of $18,756 million attributable to Intel shareholders).
    *   *Scale Insight*: JPMorgan Chase's profits in a single calendar year ($58.47B) were more than **three times the size** of Intel's entire historic transformational net loss ($19.23B) during its 2024 factory restructuring year.
*   **Source Filings**: `jpm-2024.pdf` (Consolidated Statement of Cash Flows / Net Income), `intl-2024.pdf` (Consolidated Statement of Operations)

### Q36: Capital Expenditure vs. Operational Squeeze: Interest Capitalization (Intel vs. Boeing)
*   **Query**: Contrast how Intel and Boeing leverage capitalized interest to offset their interest expenses in 2024.
*   **Category**: Cross-Company/Structural Contrast
*   **Target Ground Truth Answer**:
    *   **Intel**: Capitalized **$1.5 billion** of interest in 2024, which significantly offset its gross interest expense (net interest expense was recorded after this capitalization).
    *   **Boeing**: Did not heavily capitalize interest compared to Intel, leaving its operations exposed to a gross interest expense drag driven by its $11.8 billion loss and lower commercial airplane deliveries.
*   **Source Filings**: `intl-2024.pdf` (Notes - Property, Plant, and Equipment), `boeing-2024.pdf` (Consolidated Statements of Income / Note 14)

### Q37: Headcount Restructuring Plans (Intel vs. Boeing)
*   **Query**: Compare and contrast the workforce reduction targets and restructuring charges disclosed by Intel and Boeing in their 2024/2025 filings.
*   **Category**: Cross-Company/Structural Contrast
*   **Target Ground Truth Answer**:
    *   **Intel**: Implemented massive, structured restructuring plans. The 2024 and 2025 Restructuring Plans targeted an **approximate 15% decrease** in its core Intel workforce, resulting in restructuring charges of **$2.8 billion** in 2024 and **$2.2 billion** in 2025 (primarily severances and facility exits).
    *   **Boeing**: Did not implement a structured percentage-based headcount restructuring plan; its labor dynamics were dominated by negotiations, pay enhancements, and operational disruptions associated with the **IAM 751 union work stoppage** (33,000 workers) and the resulting new agreement.
*   **Source Filings**: `intl-2024.pdf`, `intl-2025.pdf` (Note 7 - Restructuring and Other Charges), `boeing-2024.pdf` (MD&A - Results of Operations)

### Q38: R&D Intensity Comparison (NVIDIA vs. Intel vs. Boeing) in 2025/2026
*   **Query**: Contrast the R&D intensity (R&D expense as a percentage of total consolidated revenue) of NVIDIA in FY2026 with Intel and Boeing in CY2025.
*   **Category**: Cross-Company/Structural Contrast
*   **Target Ground Truth Answer**:
    *   **NVIDIA (FY 2026)**: R&D expense was **$18,497 million** on consolidated revenue of **$215,938 million**, resulting in an R&D intensity of **8.56%**.
    *   **Intel (CY 2025)**: R&D expense was **$13,774 million** on consolidated revenue of **$52,853 million**, resulting in an R&D intensity of **26.06%**.
    *   **Boeing (CY 2025)**: R&D expense was **$2,202 million** (split across operating segments) on consolidated revenue of **$41,494 million** (BCA segment), showing a much lower physical product development intensity relative to semiconductors.
*   **Source Filings**: `nvda-2026.pdf` (Income Statement), `intl-2025.pdf` (Income Statement), `boeing-2025.pdf` (Consolidated Statements of Income)

### Q39: Geographic Concentration Risks: Taiwan and Asia Exposure (NVIDIA vs. Intel)
*   **Query**: How do NVIDIA and Intel compare in their disclosures of geographic concentration risks in Asia (specifically Taiwan) for their silicon manufacturing?
*   **Category**: Cross-Company/Structural Contrast
*   **Target Ground Truth Answer**:
    *   **NVIDIA**: Highly exposed to Asian concentration. It has no internal fabrication and relies almost entirely on Taiwan (TSMC) for advanced wafer manufacturing and packaging (CoWoS). It lists geopolitical tensions in Taiwan as a primary risk to supply continuity.
    *   **Intel**: Discloses disaggregated supply risks but mitigates them via its global manufacturing footprint (Oregon, Arizona, Ireland, Israel). However, it notes that its disaggregated tile-design strategy introduces significant dependencies on TSMC for specific advanced compute tiles (e.g., Lunar Lake/Arrow Lake), noting that any supply interruption from TSMC would cause substantial delays.
*   **Source Filings**: `nvda-2025.pdf` / `nvda-2026.pdf` (Risk Factors - Geopolitical Tensions), `intl-2025.pdf` / `intc-2025.htm` (Risk Factors - Disaggregated Tiles / TSMC)

### Q40: Legal Proceedings Contingencies (JPMorgan Chase vs. Boeing) in 2025
*   **Query**: How do the litigation and legal contingency disclosure frameworks differ between JPMorgan Chase (a financial services firm) and Boeing (an industrial manufacturer) in their 2025 10-K filings?
*   **Category**: Cross-Company/Structural Contrast
*   **Target Ground Truth Answer**:
    *   **JPMorgan Chase**: Integrates litigation liabilities directly as a core risk factor, detailing specific legal provisions, reasonably possible losses, and reserves across financial and advisory categories.
    *   **Boeing**: Focuses legal and contingency disclosures on regulatory approvals, compliance mandates (FAA oversight), and commercial program risks (such as 737 MAX certification timelines and FAA-approved quality plans).
*   **Source Filings**: `jpm-2025.pdf` (Litigation Notes / Item 1A), `boeing-2025.pdf` (MD&A - Results of Operations / Note 21)

---

## Phase 4: Segment & Footnote Deep-Dive Queries
*These queries evaluate your RAG pipeline's ability to navigate deep financial footnotes, segment disclosures, and technical accounting adjustments.*

### Q41: NVIDIA's Compute & Networking Segment Revenues (FY24–FY26)
*   **Query**: What were NVIDIA's segment revenues for the "Compute & Networking" segment across fiscal years 2024, 2025, and 2026?
*   **Category**: Simple Segment/Lookup
*   **Target Ground Truth Answer**: NVIDIA's Compute & Networking segment revenue was:
    *   **FY 2024**: $47,405 million
    *   **FY 2025**: $116,193 million
    *   **FY 2026**: $193,479 million
*   **Source Filings**: `nvda-2026.pdf` / `nvda-2026.htm` (Note 16 - Segment Information)

### Q42: Boeing's BDS Segment Operating Losses in 2024
*   **Query**: What was the total operating loss for Boeing's Defense, Space & Security (BDS) segment in 2024, and what was the primary driver of this loss?
*   **Category**: Simple Segment/Lookup
*   **Target Ground Truth Answer**: BDS reported an operating loss of **$5,413 million** in 2024 (compared to $1,764 million in 2023). This increase was primarily driven by **higher net unfavorable cumulative contract catch-up adjustments of $3,428 million** on its five major fixed-price development programs.
*   **Source Filings**: `boeing-2024.pdf` / `ba-2024.htm` (MD&A - BDS Results / Note 23)

### Q43: JPMorgan Chase's Unaudited Pro Forma First Republic Net Income Contribution (2023)
*   **Query**: According to JPMorgan Chase's pro forma financial disclosures, what was the net income contributed by First Republic Bank to JPM's consolidated results for the year ended December 31, 2023?
*   **Category**: Simple Segment/Lookup
*   **Target Ground Truth Answer**: First Republic contributed **$4.1 billion** ($4.1 billion of net income, alongside $4.4 billion of noninterest revenue and $3.7 billion of net interest income) to the Firm's consolidated results for 2023.
*   **Source Filings**: `jpm-2024.pdf` / `jpm-2024.htm` (Note 34 - Business combinations)

### Q44: NVIDIA's H20 Export Restriction Inventory Write-Down (FY 2026)
*   **Query**: What was the total charge recognized by NVIDIA in the first quarter of fiscal year 2026 due to export licensing requirements imposed on its H20 product, and what was the impact?
*   **Category**: Simple Segment/Lookup
*   **Target Ground Truth Answer**: NVIDIA recognized a **$4.5 billion charge** in the first quarter of fiscal year 2026 associated with the **H20 product** for excess inventory and purchase obligations, as a result of the USG informing the company that a license is required for H20 exports to China, causing demand to diminish.
*   **Source Filings**: `nvda-2026.pdf` / `nvda-2026.htm` (Item 7 - MD&A - Results of Operations)

### Q45: Intel's Capital Investments Classified as Construction in Progress (2024–2025)
*   **Query**: What were Intel's capital investments classified as construction in progress as of December 28, 2024, and December 27, 2025? Why did they decrease?
*   **Category**: Simple Segment/Lookup
*   **Target Ground Truth Answer**:
    *   **December 28, 2024**: $50.4 billion
    *   **December 27, 2025**: $34.5 billion
    *   *Reason for decrease*: The decrease was driven by **Arizona SCIP placing the first tranche of manufacturing assets into service** in connection with the ramp of Intel's 18A process node.
*   **Source Filings**: `intl-2025.pdf` / `intc-2025.htm` (MD&A - Capital Investments)

### Q46: Boeing's 737 MAX Customer Concessions Paid (2023–2024)
*   **Query**: What were the total concessions paid by Boeing to 737 MAX customers during the years ended December 31, 2024, and December 31, 2023?
*   **Category**: Simple Segment/Lookup
*   **Target Ground Truth Answer**: Boeing paid **$0.9 billion** in concessions in 2024 and **$0.4 billion** in 2023 to 737 MAX customers.
*   **Source Filings**: `boeing-2024.pdf` / `ba-2024.htm` (MD&A - Operating Activities / Cash Flows)

### Q47: Intel's Goodwill Reallocation and Write-down for Intel Foundry (Q1 2024)
*   **Query**: What was the non-cash goodwill impairment loss recognized by Intel for its "Intel Foundry" reporting unit in the first quarter of 2024, and why was it recorded?
*   **Category**: Simple Segment/Lookup
*   **Target Ground Truth Answer**: Intel recognized a non-cash goodwill impairment loss of **$222 million** in the first quarter of 2024 for Intel Foundry. This was recorded because, following the reallocation of goodwill on a relative fair value basis during a segment reorganization, the estimated fair value of the new Intel Foundry reporting unit was lower than its assigned carrying value. The Intel Foundry reporting unit has **no remaining goodwill**.
*   **Source Filings**: `intl-2024.pdf` / `intc-2024.htm` (Note 11 - Goodwill)

### Q48: NVIDIA's Amortization Expense of Intangible Assets (FY 2024–FY 2026)
*   **Query**: What was NVIDIA's amortization expense associated with intangible assets for fiscal years 2024, 2025, and 2026?
*   **Category**: Simple Segment/Lookup
*   **Target Ground Truth Answer**:
    *   **FY 2024**: $614 million
    *   **FY 2025**: $593 million
    *   **FY 2026**: $488 million
*   **Source Filings**: `nvda-2026.pdf` / `nvda-2026.htm` (Note 6 - Amortizable Intangible Assets)

### Q49: Boeing's Program Accounting Quantity for the 777 Program (2023–2025)
*   **Query**: Track the program accounting quantities and undelivered units under firm orders for Boeing's 777/777X program from 2023 to 2025.
*   **Category**: Multi-File/Temporal Synthesis
*   **Target Ground Truth Answer**:
    *   **2023**: Accounting Quantity: **500 units** (Undelivered: **416 units** under firm orders).
    *   **2024**: Accounting Quantity: **500 units** (Undelivered: **358 units** under firm orders).
    *   **2025**: Accounting Quantity: **650 units** (Undelivered: **560 units** under firm orders).
*   **Source Filings**: `boeing-2023.pdf`, `boeing-2024.pdf`, `boeing-2025.pdf` / `ba-2025.htm` (Item 7 - Commercial Airplanes Program accounting)

### Q50: JPMorgan Chase's Purchase Money Note Issued to the FDIC
*   **Query**: What was the principal amount, interest rate, and maturity term of the Purchase Money Note issued by JPMorgan Chase to the FDIC in connection with the First Republic acquisition?
*   **Category**: Simple Segment/Lookup
*   **Target Ground Truth Answer**: The Purchase Money Note was a **five-year, $50 billion** secured note that bears interest at a **fixed rate of 3.4%**.
*   **Source Filings**: `jpm-2024.pdf` / `jpm-2024.htm` (Note 34 - Business combinations), `jpm-2025.pdf` / `jpm-2025.htm` (Note 34)
