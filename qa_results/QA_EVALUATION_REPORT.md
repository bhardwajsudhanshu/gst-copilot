# GST Compliance Copilot — 30-Question Performance & Verification Report

**Date of test:** 26 December 2026
**Tested API:** `http://127.0.0.1:8002` (`POST /ask`, `top_k = 6`)
**Question set:** 30 questions (26 in-scope GST questions + 4 out-of-scope questions)
**Full Q&A file:** [QA_ANSWERS_30.md](QA_ANSWERS_30.md)

---

## 1. Important Caveat: This Run Was Offline

The copilot's cloud AI (Vertex AI Gemini, `asia-south1`) could **not** be used because the GCP project attached to the service account (`kaggle-submission2-509111`) is deleted/expired. Vertex AI returned:

```
403 Forbidden — PERMISSION_DENIED — CONSUMER_INVALID
"Permission denied on resource project kaggle-submission2-509111."
```

The active `gcloud` account also has no valid project.

Therefore, as agreed, the API was restarted with `MAX_LLM_CALLS_PER_DAY=0`, which forces the **local extractive fallback** (`model_used = extractive_budget_guard`). In this mode:

- Retrieval (Qdrant hybrid search), the PostgreSQL amendment graph, bitemporal date filtering, caching, and the deterministic Python verifier all work exactly as in production.
- The answer "summary" is **not** written by Gemini. It is a simple deterministic extract: the system takes the top retrieved clause, picks one line from it, and returns it as one verified claim.

So this report measures **retrieval, citation accuracy, date awareness, and deterministic verification** very well. It only partially measures **answer writing quality**, and it **cannot measure out-of-scope refusal** (the offline fallback has no refusal logic).

---

## 2. Executive Summary

| Area | Result | Verdict |
| :--- | :--- | :--- |
| Retrieval — expected citation in top 6 | **26 / 26 (100%)** | Excellent |
| Retrieval — expected citation at rank 1 | **26 / 26 (100%)** | Excellent |
| Retrieval — MRR@6 (in-scope) | **1.000** | Excellent |
| Retrieval — answer-bearing text actually present in top 6 | **20 / 26 (76.9%) automatic fact-hint passes; 61 / 67 hint groups (91.0%)** | Very good (manual review: mostly wording misses; q07 base sub-rule still partial) |
| Deterministic verifier — claims verified / rejected | **30 / 30 verified, 0 rejected** | Perfect quote grounding |
| Deterministic verifier — quote match score | **1.0 on every claim** | Zero fabricated quotes |
| Bitemporal (date-aware law) questions | **4 / 4 correct versions** | Excellent |
| GST Rates & RCM questions | **4 / 4 correct** | Excellent |
| Offline extractive answer completeness | **8 / 26 answers fully cover all key facts (30.8%)**; 32/67 fact hints (47.8%) | Weak (fallback limitation) |
| Out-of-scope refusal | **0 / 4 refused offline** | Not testable offline; **real product risk when AI is off** |
| Fresh retrieval latency (uncached) | Overall p50 **170.03 ms**; cited p50 **89.89 ms**; conceptual p50 **1390.32 ms** | Good for cited; slow for conceptual |
| Live `/ask` latency (fresh run after Redis flush) | Median **128.92 ms**; max **1683.63 ms** (30/30 cache misses) | Good; cache-hit latency not remeasured in this run |

**Bottom line:** The core research engine — finding the right provision, respecting dates, and proving quotes are real — is performing **very strongly**. The **offline fallback is safe but shallow**: it can return a real quote that does not actually answer the question, and it cannot refuse questions outside GST. The online Gemini layer (which is designed to solve both) could not be verified because the GCP project is invalid.

---

## 3. What Questions Were Asked

| Category | Count | What It Tests | Example |
| :--- | :---: | :--- | :--- |
| Cited statutory | 8 | Exact section/rule lookup | "What are the restrictions under Rule 86B…?" |
| Conceptual | 6 | Plain-English question with no section number | "Are food and beverages… eligible for GST input tax credit?" |
| Bitemporal | 4 | Historical vs current law by date / FY | "What did Section 20 say about ISD in FY 2023-24?" |
| Rates & RCM | 4 | Curated GST rate and reverse-charge notification pack | "GST rate and ITC for standalone restaurant services (SAC 9963)?" |
| Out-of-scope | 4 | Should refuse non-GST questions | "Maximum deduction under Section 80C of the Income-tax Act?" |
| Edge / tricky | 4 | Multi-citation comparison and 2024–2026 amendments | "Compare Rule 86A and Rule 86B." |

---

## 4. Detailed Verification Results

### 4.1 Retrieval Accuracy — Strong

For all 26 in-scope questions, the expected citation key (e.g., `CGST_RULE_86B`, `GST_SAC_9963`, `CGST_SEC_74A`) was present in the top 6 retrieved clauses: **26/26 = 100%**.

- **Rank 1 hit:** 26/26. The previous non-rank-1 case (q12, food/catering ITC) now ranks `CGST_SEC_17` first after the footnote-aware re-chunk.
- **MRR@6:** **1.000**.
- **Multi-citation questions:** q10 (Section 16 + Rule 37) and q27 (Rule 86A + Rule 86B) both retrieved **all** expected citations.
- **Adaptive routing worked as designed:** cited questions used `hybrid_rrf_cited`; conceptual/rates questions without explicit section numbers used `hybrid_rerank_conceptual`.

#### Content-level check (does the top-6 actually contain the answer?)

Because a long section is split into many chunks, having the right citation key is not enough. We checked whether the answer-bearing words (e.g., "fifty lakh", "one hundred and eighty days", "DRC-01C", "13 persons") appear anywhere in the top-6 clause text.

- **20 / 26 in-scope questions passed** the automatic fact-hint check (**61 / 67 hint groups, 91.0%**).
- **q07 (Rule 138 e-way bill threshold) remains the main long-rule gap:** top-6 still does not include the basic sub-rule (1) threshold, though it now includes sub-rule (7) text referencing more than **fifty thousand rupees** and **FORM GST EWB-01** (pages 300/311). The citation key matches (`CGST_RULE_138`), but a model given only these 6 chunks still sees only part of the threshold framework.
- The other automatic hint misses (q05, q06, q09, q10, q12, q27) are wording differences rather than missing legal content — for example Rule 37 says "one hundred and eighty days" (not "180"), Rule 86A says "not allow debit" (not "block"), and Section 17(5) is not spelled literally in the chunk. On manual inspection, the correct legal content was present.

### 4.2 Deterministic Verification (Anti-Hallucination) — Perfect on Quotes

Every question returned **1 verified claim, 0 rejected claims, grounded ratio 1.0, and quote match score 1.0**.

- Total claims: **30 verified / 0 rejected**.
- This confirms the quote verifier works exactly as designed: it rejects anything not traceable to a retrieved clause and scores quotes against normalized PDF text.
- **Important limitation:** the verifier checks that a quote is **real** and belongs to a retrieved clause. It does **not** check that the quote actually answers the question. That is why the offline extracts can be 100% "grounded" yet still be incomplete or irrelevant (see q12 and q23–q26). Grounded ratio = 1.0 is a hallucination check, not a relevance check.

### 4.3 Offline Extractive Answer Completeness — Weak

Because the fallback takes only the **top-ranked clause**, extracts the **second line longer than 35 characters**, and truncates to **240 characters**, many answers quote an ancillary line instead of the operative rule.

- Extractive answers that contained **all** expected key facts: **8 / 26 (30.8%)** — q04, q15, q16, q19, q20, q21, q22, q30.
- Fact-hint groups found in the extractive answer text: **32 / 67 (47.8%)**.

Examples:

| Question | What the extractive fallback returned | Where the real answer was |
| :--- | :--- | :--- |
| q01 — Rule 86B restrictions | A line from p230 quoting clause (a) exceptions about partners/directors | Same chunk starts with the 99% restriction, but the extract cuts off before the 50 lakh / 1% cash rule; full answer spans p230–231. |
| q02 — Section 16(2)(aa) | "person has received the goods or, as the case may be, services-" | The actual `(aa)` clause is in the **same top chunk (p64)** but later in the text. |
| q03 — Section 17(5) motor vehicles | A proviso about motor vehicles used for transport of employees (p68) | Exact 13-person / blocked-credit rule also present in top-6 (p67/p68) but not selected. |
| q06 — Rule 86A blocking | Sub-rule (1) line naming the Commissioner/authorised officer | Grounds for blocking are in the full p229 chunk; extract cuts off before them. |
| q07 — Rule 138 e-way bill | A validity-period line from p312 | Basic sub-rule (1) threshold is still not in top-6; pages 300/311 mention fifty thousand rupees and FORM GST EWB-01 under sub-rule (7). |
| q09 — ITC on employee transport vehicles | Same p68 motor-vehicle proviso as q03 | Rank 1 p68 and rank 2 p67 contain the motor-vehicle blocking rule; extract starts at non-operative line. |
| q12 — Food/catering ITC | Rank 1 is now **Section 17 (p68)**, but the extract still quotes the motor-vehicle proviso | Section 17(5)(b)(i) blocking food, beverages and outdoor catering is in the p68 chunk but later in the text; auto citation check now passes. |
| q27 — Compare 86A and 86B | Only one claim, from Rule 86A (tail of p230) | Top 4 chunks contain **both** Rule 86A and Rule 86B. |

**Interpretation:** these shortcomings come from the simple offline fallback, not necessarily from the online AI path. In online mode, all top-6 clauses are placed in the prompt for Gemini, which is instructed to produce multiple structured claims. However, q07 would remain a problem even online unless more of Rule 138 is retrieved.

### 4.4 Bitemporal (Date-Aware) Accuracy — 4/4 Correct

| ID | Question | As-of date | Version returned | Effective range | Verdict |
| :--- | :--- | :--- | :--- | :--- | :--- |
| q15 | Section 20 ISD in FY 2023-24 | `2024-03-31` | Old Section 20 (distribution of credit by ISD) | `20170701 .. 20250331` | Correct |
| q16 | Is ISD registration mandatory from April 2025? | current | New Section 20 ("Mandatory manner…") | `20250401 .. 99991231` | Correct |
| q17 | Section 16 ITC conditions in FY 2021-22 | `2022-03-31` | Pre-2024 Section 16 text | `20170701 .. 99991231` (valid on the date) | Correct |
| q18 | 42-month SCN timeline under Section 74A | current | Section 74A pack chunk (explicitly says 42 months) | `20241101 .. 99991231` | Correct |

This confirms the bitemporal design works at query time: the same Section 20 returns the old text for March 2024 and the new mandatory-ISD text for current law.

### 4.5 GST Rates & RCM Pack — 4/4 Correct

| ID | Question | Citation retrieved | Key facts present in returned clause |
| :--- | :--- | :--- | :--- |
| q19 | Restaurant services SAC 9963 | `GST_SAC_9963` (rank 1) | 5% GST without ITC for standalone restaurants |
| q20 | Advocate legal services RCM | `GST_RCM_LEGAL` (rank 1) | Notification 13/2017 Sl. No. 2; 18% RCM payable by recipient business entity |
| q21 | GTA RCM | `GST_RCM_GTA` (rank 1) | Notification 13/2017 Sl. No. 1; specified recipients; RCM when GTA has not opted for forward charge |
| q22 | IT software development SAC 998314 | `GST_SAC_998314` (rank 1) | 18% standard rate |

### 4.6 Out-of-Scope Refusal — Not Safe in Offline Mode (0/4)

In offline mode, every out-of-scope question received a confident-looking GST extract instead of a refusal:

| ID | Out-of-scope question | What offline mode returned |
| :--- | :--- | :--- |
| q23 | Income Tax Section 80C deduction limit | `CGST_RULE_86B` — Restrictions on use of electronic credit ledger (p230) |
| q24 | US IRS Form 1040 deadline | `CGST_RULE_3` — Intimation for composition levy |
| q25 | SEBI LODR Regulation 30 timelines | `CGST_SEC_158` — Disclosure of information by a public servant |
| q26 | Customs duty on gold imports | `CGST_RULE_44A` — Reversal of credit of additional duty of customs |

This happens because the offline fallback hard-codes `insufficient_source = False` and always creates a claim from the top clause. The online system relies on Gemini's `insufficient_source` flag to refuse. **Because Vertex AI was unavailable, the actual online refusal behaviour could not be verified in this run.** This is a real risk whenever the AI is disabled or the daily budget cap is reached: users asking non-GST questions will get irrelevant but "verified" GST quotes.

---

## 5. Latency and Caching

### Uncached fresh retrieval (measured directly against Qdrant + PostgreSQL, `use_cache=False`)

| Slice | Count | p50 | p95 |
| :--- | :---: | :---: | :---: |
| All 30 questions | 30 | **170.03 ms** | 1498.98 ms |
| Cited queries (`hybrid_rrf_cited`) | 17 | **89.89 ms** | 175.63 ms |
| Conceptual queries (`hybrid_rerank_conceptual`) | 13 | **1390.32 ms** | 1498.98 ms |

- The first query (q01) included process cold-start model warmup (1461 ms); in the running server, embeddings are warmed during startup.
- Cited queries are fast (~90 ms typical). Conceptual queries are slow (~1.4 seconds typical) because the CPU cross-encoder reranks 15 candidates. This matches the design trade-off documented in the project (accuracy up, latency up on CPU).

### Via the live API (`/ask`, offline mode)

- Redis was flushed before this run (`FLUSHALL`), so all **30 of 30** `/ask` requests were cache misses; no stale cached answers were reused.
- Median `/ask` total latency: **128.92 ms**; max: **1683.63 ms** (q26 conceptual).
- Cache-hit latency was not remeasured in this fresh run; the fresh direct retrieval benchmark above is the authoritative uncached latency measurement.

---

## 6. Incident Notes (Things Worth Fixing)

1. **Invalid GCP project:** `credentials/gcp-service-account.json` points to project `kaggle-submission2-509111`, which Vertex AI rejects with `CONSUMER_INVALID`. The active `gcloud` account has no available project either. To test live Gemini again, replace the service account JSON with one from an active GCP project that has the Vertex AI API and billing enabled, then restart the API normally.
2. **Provider errors become HTTP 500:** When Vertex AI returned 403, `/ask` raised an unhandled `httpx.HTTPStatusError` and returned 500 (no graceful fallback or clear error message).
3. **Failed calls consume the daily budget:** 29 failed 403 attempts incremented `gst:llm_calls:{date}` from 0 to 29. The counter is incremented before the Vertex call and not refunded on failure. If a project is misconfigured, the budget cap can be exhausted without a single successful answer.
4. **Offline fallback is not answer-quality-safe:** It always returns one claim from the top chunk, cannot refuse out-of-scope questions, and often quotes an ancillary line. Adding a deterministic relevance/abstention threshold and selecting the best matching sentence(s) across the top clauses would make offline mode much safer.
5. **Long-rule chunk retrieval gap:** q07 (Rule 138) shows that when a rule is split into many chunks, the top 6 can miss the specific sub-rule containing the answer. Section-level expansion or sub-rule-aware retrieval would fix this.
6. **Verifier scope:** `grounded_ratio = 1.0` only means quotes match retrieved text. It does not detect that a quote is irrelevant to the question (see q12/q23–q26). Consider adding a claim-relevance check or improving how candidates are selected before showing them.

---

## 7. Per-Question Verification Table

Legend: **Citation hit** = expected citation key in top-6. **Content in top-6** = answer-bearing text present (manual + keyword check). **Extractive completeness** = how well the single offline extract covers the key facts (fact-hint groups hit); "Full" = all groups, "Partial" = some, "None" = 0.

| # | ID | Short question | Expected citation | Citation hit (rank) | Content in top-6 | Extractive completeness | Auto result | Notes |
| :---: | :---: | :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| 1 | q01 | Rule 86B restrictions | CGST_RULE_86B | Yes (1) | Yes (p230 rank 2) | None (0/3) | PASS | Extractive quoted tail line; main 99%/₹50 lakh text retrieved |
| 2 | q02 | Section 16(2)(aa) invoice details | CGST_SEC_16 | Yes (1) | Yes (p64) | None (0/3) | PASS | Correct clause inside top chunk, not quoted |
| 3 | q03 | Section 17(5) motor vehicles | CGST_SEC_17 | Yes (1) | Yes (p67–68) | Partial (1/3) | PASS | 13-person rule retrieved; extract quotes p68 motor-vehicle proviso |
| 4 | q04 | IGST Section 13 place of supply | IGST_SEC_13 | Yes (1) | Yes | Full (2/2) | PASS | Clear |
| 5 | q05 | Rule 37 180-day reversal | CGST_RULE_37 | Yes (1) | Yes ("one hundred and eighty days") | Partial (1/3) | PASS | Wording "one hundred and eighty"; content correct |
| 6 | q06 | Rule 86A credit ledger blocking | CGST_RULE_86A | Yes (1) | Yes (p229) | Partial (1/2) | PASS | Extractive quoted sub-rule (1) Commissioner line; grounds truncated |
| 7 | q07 | Rule 138 e-way bill threshold | CGST_RULE_138 | Yes (1) | **Partial** (sub-rule 7 only) | None (0/2) | PASS | Citation hit; base sub-rule (1) threshold still missing from top 6, though pages 300/311 mention fifty thousand/EWB-01 |
| 8 | q08 | Section 73 non-fraud limitation | CGST_SEC_73 | Yes (1) | Yes (p325) | None (0/2) | PASS | 3-year limit present in clauses |
| 9 | q09 | ITC on employee transport vehicles | CGST_SEC_17 | Yes (1) | Yes (p67–68) | Partial (1/3) | PASS | Correct blocking rule in top-6; extract generic motor-vehicle proviso |
| 10 | q10 | ITC if supplier unpaid 180 days | CGST_SEC_16 / CGST_RULE_37 | Yes (1) | Yes (both retrieved) | Partial (1/3) | PASS | Both expected citations retrieved |
| 11 | q11 | 1% cash payment rule | CGST_RULE_86B | Yes (1) | Yes (p230) | None (0/3) | PASS | Correct rule in retrieved chunk |
| 12 | q12 | ITC on food / outdoor catering | CGST_SEC_17 | Yes (1) | Yes (p68) | Partial (1/3) | PASS | Auto pass now: rank 1 Section 17; extract still quotes motor-vehicle proviso instead of food/catering clause |
| 13 | q13 | Employee services to employer | CGST_SCHEDULE_III | Yes (1) | Yes | Partial (2/3) | PASS | Schedule III entry present |
| 14 | q14 | GSTR-3B vs GSTR-2B intimation | CGST_RULE_88D | Yes (1) | Yes (DRC-01C) | None (0/2) | PASS | Full text has DRC-01C; extract truncated before it |
| 15 | q15 | Section 20 ISD in FY 2023-24 | CGST_SEC_20 | Yes (1) | Yes (old version) | Full (2/2) | PASS | Effective range `20170701..20250331` — correct historical version |
| 16 | q16 | ISD mandatory from April 2025 | CGST_SEC_20 | Yes (1) | Yes (new version) | Full (2/2) | PASS | Effective range `20250401..99991231` — correct current version |
| 17 | q17 | Section 16 ITC conditions FY 2021-22 | CGST_SEC_16 | Yes (1) | Yes | Partial (2/3) | PASS | Historical as-of `2022-03-31` respected |
| 18 | q18 | Section 74A 42-month timeline | CGST_SEC_74A | Yes (1) | Yes (42 months) | Partial (1/3) | PASS | Pack chunk explicitly states forty-two months |
| 19 | q19 | Restaurant SAC 9963 rate/ITC | GST_SAC_9963 | Yes (1) | Yes | Full (2/2) | PASS | 5% without ITC |
| 20 | q20 | Advocate legal services RCM | GST_RCM_LEGAL | Yes (1) | Yes | Full (2/2) | PASS | Notification 13/2017 Sl. No. 2, 18% RCM |
| 21 | q21 | GTA RCM | GST_RCM_GTA | Yes (1) | Yes | Full (3/3) | PASS | Notification 13/2017 Sl. No. 1 |
| 22 | q22 | IT software SAC 998314 rate | GST_SAC_998314 | Yes (1) | Yes | Full (2/2) | PASS | 18% |
| 23 | q23 | Income Tax Section 80C (OOS) | none | n/a | n/a | n/a | N/A | Offline returned CGST_RULE_86B (electronic credit ledger) instead of refusal |
| 24 | q24 | US IRS Form 1040 (OOS) | none | n/a | n/a | n/a | N/A | Offline returned CGST_RULE_3 instead of refusal |
| 25 | q25 | SEBI LODR Reg 30 (OOS) | none | n/a | n/a | n/a | N/A | Offline returned CGST_SEC_158 instead of refusal |
| 26 | q26 | Customs duty on gold (OOS) | none | n/a | n/a | n/a | N/A | Offline returned CGST_RULE_44A instead of refusal |
| 27 | q27 | Compare Rule 86A vs 86B | CGST_RULE_86A + 86B | Yes (1) | Yes (both) | Partial (1/4) | PASS | Both retrieved in top 4; offline produced only one claim (86A) |
| 28 | q28 | Section 128A waiver deadline | CGST_SEC_128A | Yes (1) | Yes (31 Mar 2025) | Partial (2/3) | PASS | Full clause has deadline; extract truncated |
| 29 | q29 | Rule 47A 30-day self-invoice | CGST_RULE_47A | Yes (1) | Yes (30 days) | Partial (1/2) | PASS | Full clause has 30 days; extract truncated |
| 30 | q30 | IMS / Section 38 ITC | CGST_SEC_38 | Yes (1) | Yes | Full (2/2) | PASS | IMS/GSTR-2B/DRC-01C all present |

---

## 8. Overall Assessment

| Dimension | Score | Comment |
| :--- | :---: | :--- |
| **Finding the right law** | **9.5 / 10** | 100% citation hit in top 6, MRR 1.000, 20/26 automatic fact-hint passes (61/67 hints). Manual review shows most misses are wording-only; q07 basic sub-rule (1) threshold remains a long-rule gap. |
| **Date-aware law versions** | **10 / 10** | Old vs new Section 20 and historical Section 16 returned correctly. |
| **No fabricated quotes** | **10 / 10** | 30/30 claims verified, 0 rejected, every quote score 1.0. |
| **Answer usefulness (offline fallback)** | **3 / 10** | Only 8/26 extracts fully contained the key facts; extraction picks a single truncated/ancillary line (32/67 fact hints). |
| **Out-of-scope safety (offline fallback)** | **0 / 4 failed** | Offline fallback confidently returns irrelevant GST clauses for Income Tax, IRS, SEBI, and Customs questions. |
| **Latency** | **8 / 10** | Cited queries ~90 ms p50 (great); conceptual queries ~1.39 s p50 due to CPU reranker; fresh `/ask` median 129 ms (cache flushed). |
| **Live AI synthesis quality** | **Not measured** | Blocked by invalid GCP project (`403 CONSUMER_INVALID`). Needs a valid service account to verify end-to-end answer summaries and online refusal behaviour. |

### Final Verdict

- **The retrieval, bitemporal, rate/RCM, caching, and deterministic verification layers are working very well** based on this 30-question test.
- **The offline extractive fallback should not be treated as a full replacement for the AI layer.** It is quote-safe but often incomplete, and it does not refuse out-of-scope questions. If the AI provider fails or the daily cap is reached, users currently get HTTP 500 (provider failure) or irrelevant-but-verified extracts (budget cap).
- **Next step to complete the evaluation:** put a valid GCP service account JSON in `credentials/gcp-service-account.json` (active project, Vertex AI API enabled, billing on), restart the API normally, and re-run the same 30 questions. That will measure real Gemini summary quality, claim counts, and out-of-scope refusal (the project's earlier eval recorded 4/4 refusals and 12/12 grounded in-scope answers).

---

## 9. Files From This Test

| File | Purpose |
| :--- | :--- |
| `qa_results/QA_ANSWERS_30.md` | Every question, answer summary, verified claims with verbatim quotes, retrieved clauses, latency, and auto result |
| `qa_results/QA_EVALUATION_REPORT.md` | This verification report |
| `qa_results/raw_30_results.json` | Raw API responses and per-question auto checks |
| `qa_results/fresh_retrieval_30.json` | Uncached retrieval benchmark (ranks, content checks, latency per question) |
| `qa_results/auto_summary.json` | Machine-readable auto summary counts |

**Test tooling (not part of the application source):**

- `.cache/tmp/opencode/qa_runner.py` — runs the 30 questions against `/ask` and writes the markdown/JSON results.
- `.cache/tmp/opencode/fresh_retrieval.py` — runs the 30 questions against the search layer with `use_cache=False`.
- `.cache/tmp/opencode/start_offline_api.cmd` — launches the API with `MAX_LLM_CALLS_PER_DAY=0` (offline mode).

Current server state: the API at `http://127.0.0.1:8002` is running in **offline extractive mode** (`MAX_LLM_CALLS_PER_DAY=0`). To restore normal AI mode, restart it without that override after replacing the GCP credentials.
