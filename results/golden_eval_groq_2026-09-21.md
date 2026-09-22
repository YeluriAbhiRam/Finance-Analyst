# Golden RAG Evaluation Report

**Run date:** 2026-09-21  
**Golden dataset:** rag-golden-queries.md  
**Source matching:** company aliases and `.pdf`/`.htm`/`.html` extensions normalized.

## Overall Results

| Metric | Result |
|---|---:|
| Queries evaluated | 2 |
| Evaluation errors | 2 |
| Valid for baseline comparison | No |
| Average source recall | 0.000 |
| Average source precision | 0.000 |
| Average numeric recall | 0.000 |
| Strict passes | 0/2 |
| Strict pass rate | 0.0% |

### Metric Definitions

- **Source recall:** fraction of required filing sources retrieved after relevance grading.
- **Source precision:** fraction of retrieved filing sources that were expected sources.
- **Numeric recall:** fraction of numeric values in the golden answer that also appear in the generated answer.
- **Strict pass:** all expected sources retrieved, numeric recall at least 0.5, and no fallback response.

## Per-Query Breakdown

| Q | Status | Source Recall | Source Precision | Numeric Recall | Retrieved / Kept Chunks | Fallback | Source Coverage |
|---:|:---:|---:|---:|---:|---:|:---:|---:|
| 1 | Error | 0.000 | 0.000 | 0.000 | 0 / 0 | No | 0/1 |
| 2 | Error | 0.000 | 0.000 | 0.000 | 0 / 0 | No | 0/2 |

## Lowest-Scoring Queries

| Q | Combined Score | Source Recall | Numeric Recall | Title |
|---:|---:|---:|---:|---|
| 1 | 0.000 | 0.000 | 0.000 | Boeing's 2023 Consolidated Performance |
| 2 | 0.000 | 0.000 | 0.000 | Intel's RibbonFET and PowerVia Architectural Technologies |

## Highest-Scoring Queries

| Q | Combined Score | Source Recall | Numeric Recall | Title |
|---:|---:|---:|---:|---|
| 1 | 0.000 | 0.000 | 0.000 | Boeing's 2023 Consolidated Performance |
| 2 | 0.000 | 0.000 | 0.000 | Intel's RibbonFET and PowerVia Architectural Technologies |

## Query Details

### Q1: Boeing's 2023 Consolidated Performance

**Query:** What was Boeing's total consolidated revenue and GAAP net loss attributable to shareholders in 2023?

**Expected sources:** ba-2023  
**Retrieved sources:** None  
**Matched sources:** None

**Metrics:** source recall 0.000; source precision 0.000; numeric recall 0.000; fallback no.

**Evaluation error:** APIStatusError: Error code: 413 - {'error': {'message': 'Request too large for model `openai/gpt-oss-120b` in organization `org_01m2zf1t5ze3wsfe4hh2t341gr` service tier `on_demand` on tokens per minute (TPM): Limit 8000, Requested 17750, please reduce your message size and try again. Need more tokens? Upgrade to Dev Tier today at https://console.groq.com/settings/billing', 'type': 'tokens', 'code': 'rate_limit_exceeded'}}

### Q2: Intel's RibbonFET and PowerVia Architectural Technologies

**Query:** What are the two breakthrough transistor and power routing technologies introduced in Intel's 18A process node, and what does each do?

**Expected sources:** intc-2024, intc-2025  
**Retrieved sources:** None  
**Matched sources:** None

**Metrics:** source recall 0.000; source precision 0.000; numeric recall 0.000; fallback no.

**Evaluation error:** RateLimitError: Error code: 429 - {'error': {'message': 'Rate limit reached for model `openai/gpt-oss-120b` in organization `org_01m2zf1t5ze3wsfe4hh2t341gr` service tier `on_demand` on tokens per minute (TPM): Limit 8000, Used 7981, Requested 1638. Please try again in 12.1425s. Need more tokens? Upgrade to Dev Tier today at https://console.groq.com/settings/billing', 'type': 'tokens', 'code': 'rate_limit_exceeded'}}
