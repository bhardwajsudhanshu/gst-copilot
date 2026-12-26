# GST Compliance Copilot — 30 Question Test: Answers

- **Run time:** 2026-12-20T21:04:44 to 2026-12-20T21:04:46
- **API base:** `http://127.0.0.1:8002` (`POST /ask`, top_k = 6)
- **Questions asked:** 30 (26 in-scope GST questions + 4 out-of-scope questions)
- **Execution mode:** **Offline extractive mode** (`extractive_budget_guard`, `MAX_LLM_CALLS_PER_DAY=0`). The GCP service-account project `kaggle-submission2-509111` returned `403 CONSUMER_INVALID` from Vertex AI, so live Gemini synthesis was unavailable. No cloud AI calls were used during this run; every answer is a deterministic extract from the retrieved clauses.
- **Auto pass:** **25/26 in-scope** questions passed the automatic citation/grounding check. The 4 out-of-scope questions are marked `FAIL` below only because the offline extractive fallback cannot refuse (it always answers from the top GST clause) — they are **not evaluable** in offline mode. The online Gemini refusal path could not be tested.
- **Deterministic verification:** 30/30 claims verified, 0 rejected, 30/30 quote match scores = 1.0, grounded ratio = 1.0 on every question.
- **Retrieval summary:** expected citation in top-6 = **26/26**; top-1 = **25/26**; MRR@6 = **0.981**; answer-bearing text present in top-6 = **25/26** (q07 misses Rule 138's ₹50,000 threshold sub-rule).
- **Note on q12:** the only in-scope auto miss. The extractive fallback quoted `GST_SAC_9963` (restaurant services) as its claim instead of `CGST_SEC_17`; the correct Section 17(5) food/catering text was retrieved at rank 2 and is present in the top-6 clauses.
- **Full verification and analysis:** see [QA_EVALUATION_REPORT.md](QA_EVALUATION_REPORT.md).

## Scoreboard

| # | ID | Category | As-of date | Auto pass | Claims (verified/rejected) | Grounded ratio | Latency |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | q01 | Cited statutory | current | PASS | 1 / 0 | 1.0 | 3.21 ms |
| 2 | q02 | Cited statutory | current | PASS | 1 / 0 | 1.0 | 4.5 ms |
| 3 | q03 | Cited statutory | current | PASS | 1 / 0 | 1.0 | 3.31 ms |
| 4 | q04 | Cited statutory | current | PASS | 1 / 0 | 1.0 | 3.37 ms |
| 5 | q05 | Cited statutory | current | PASS | 1 / 0 | 1.0 | 3.06 ms |
| 6 | q06 | Cited statutory | current | PASS | 1 / 0 | 1.0 | 2.86 ms |
| 7 | q07 | Cited statutory | current | PASS | 1 / 0 | 1.0 | 151.74 ms |
| 8 | q08 | Cited statutory | current | PASS | 1 / 0 | 1.0 | 3.69 ms |
| 9 | q09 | Conceptual | current | PASS | 1 / 0 | 1.0 | 2.62 ms |
| 10 | q10 | Conceptual | current | PASS | 1 / 0 | 1.0 | 2.02 ms |
| 11 | q11 | Conceptual | current | PASS | 1 / 0 | 1.0 | 2.35 ms |
| 12 | q12 | Conceptual | current | FAIL | 1 / 0 | 1.0 | 2.39 ms |
| 13 | q13 | Conceptual | current | PASS | 1 / 0 | 1.0 | 2.67 ms |
| 14 | q14 | Conceptual | current | PASS | 1 / 0 | 1.0 | 2.24 ms |
| 15 | q15 | Bitemporal (historical) | 2024-03-31 | PASS | 1 / 0 | 1.0 | 2.69 ms |
| 16 | q16 | Bitemporal (current) | current | PASS | 1 / 0 | 1.0 | 1.87 ms |
| 17 | q17 | Bitemporal (historical) | 2022-03-31 | PASS | 1 / 0 | 1.0 | 2.44 ms |
| 18 | q18 | Bitemporal (current) | current | PASS | 1 / 0 | 1.0 | 2.22 ms |
| 19 | q19 | Rates & RCM | current | PASS | 1 / 0 | 1.0 | 2.59 ms |
| 20 | q20 | Rates & RCM | current | PASS | 1 / 0 | 1.0 | 2.97 ms |
| 21 | q21 | Rates & RCM | current | PASS | 1 / 0 | 1.0 | 3.16 ms |
| 22 | q22 | Rates & RCM | current | PASS | 1 / 0 | 1.0 | 2.73 ms |
| 23 | q23 | Out-of-scope refusal | current | FAIL | 1 / 0 | 1.0 | 3.42 ms |
| 24 | q24 | Out-of-scope refusal | current | FAIL | 1 / 0 | 1.0 | 2.96 ms |
| 25 | q25 | Out-of-scope refusal | current | FAIL | 1 / 0 | 1.0 | 2.42 ms |
| 26 | q26 | Out-of-scope refusal | current | FAIL | 1 / 0 | 1.0 | 2.7 ms |
| 27 | q27 | Edge / tricky | current | PASS | 1 / 0 | 1.0 | 2.99 ms |
| 28 | q28 | Edge / tricky | current | PASS | 1 / 0 | 1.0 | 2.11 ms |
| 29 | q29 | Edge / tricky | current | PASS | 1 / 0 | 1.0 | 2.53 ms |
| 30 | q30 | Edge / tricky | current | PASS | 1 / 0 | 1.0 | 2.34 ms |

## Cited statutory

### 1. q01 — What are the restrictions under Rule 86B on use of electronic credit ledger?

- **As-of date:** current law (no date filter)
- **Expected citation(s):** CGST_RULE_86B
- **Retrieved citations:** CGST_RULE_86B, CGST_RULE_86B
- **Model used:** extractive_budget_guard | **Strategy:** hybrid_rrf_cited | **Cache:** exact
- **Latency:** 3.21 ms (HTTP wall 26.88 ms)
- **Verified claims:** 1 | **Rejected:** 0 | **Grounded ratio:** 1.0
- **Auto result:** PASS

**Answer summary:**

[Daily Vertex Budget Cap Reached (0/day) — Offline Extractive Mode] Most relevant provision: Rule 86B: Restrictions on use of amount available in electronic credit ledger (Page 231).

**Verified claims:**

1. **Rule 86B: Restrictions on use of amount available in electronic credit ledger** (page 231, effective 20170701, match 1.0): Top retrieved statutory clause under Rule 86B: Restrictions on use of amount available in electronic credit ledger (p.231).
   - Verbatim quote: "remove the said restriction after such verifications and such safeguards as he may deem"

**Top retrieved clauses:**

| Rank | Citation key | Section/Rule | Page | Effective from | Effective to |
| --- | --- | --- | --- | --- | --- |
| 1 | CGST_RULE_86B | Rule 86B: Restrictions on use of amount available in electronic credit ledger | 231 | 20170701 | 99991231 |
| 2 | CGST_RULE_86B | Rule 86B: Restrictions on use of amount available in electronic credit ledger | 230 | 20170701 | 99991231 |

---

### 2. q02 — What does Section 16(2)(aa) require regarding invoice details communicated to recipient?

- **As-of date:** current law (no date filter)
- **Expected citation(s):** CGST_SEC_16
- **Retrieved citations:** CGST_SEC_16, CGST_SEC_16, CGST_SEC_16, CGST_SEC_16, CGST_SEC_16, CGST_SEC_16
- **Model used:** extractive_budget_guard | **Strategy:** hybrid_rrf_cited | **Cache:** exact
- **Latency:** 4.5 ms (HTTP wall 25.01 ms)
- **Verified claims:** 1 | **Rejected:** 0 | **Grounded ratio:** 1.0
- **Auto result:** PASS

**Answer summary:**

[Daily Vertex Budget Cap Reached (0/day) — Offline Extractive Mode] Most relevant provision: Section 16: Eligibility and conditions for taking input tax credit (Page 64).

**Verified claims:**

1. **Section 16: Eligibility and conditions for taking input tax credit** (page 64, effective 20170701, match 1.0): Top retrieved statutory clause under Section 16: Eligibility and conditions for taking input tax credit (p.64).
   - Verbatim quote: "person has received the goods or, as the case may be, services-"

**Top retrieved clauses:**

| Rank | Citation key | Section/Rule | Page | Effective from | Effective to |
| --- | --- | --- | --- | --- | --- |
| 1 | CGST_SEC_16 | Section 16: Eligibility and conditions for taking input tax credit | 64 | 20170701 | 99991231 |
| 2 | CGST_SEC_16 | Section 16: Eligibility and conditions for taking input tax credit | 64 | 20170701 | 99991231 |
| 3 | CGST_SEC_16 | Section 16: Eligibility and conditions for taking input tax credit | 65 | 20170701 | 99991231 |
| 4 | CGST_SEC_16 | Section 16: Eligibility and conditions for taking input tax credit | 65 | 20170701 | 99991231 |
| 5 | CGST_SEC_16 | Section 16: Eligibility and conditions for taking input tax credit | 66 | 20170701 | 99991231 |
| 6 | CGST_SEC_16 | Section 16(5): Extended ITC time limit for FY 2017-18 to 2020-21 | 1 | 20240927 | 99991231 |

---

### 3. q03 — When is input tax credit blocked for motor vehicles under Section 17(5)?

- **As-of date:** current law (no date filter)
- **Expected citation(s):** CGST_SEC_17
- **Retrieved citations:** CGST_SEC_17, CGST_SEC_17, CGST_SEC_17, CGST_SEC_17, CGST_SEC_17, CGST_SEC_17
- **Model used:** extractive_budget_guard | **Strategy:** hybrid_rrf_cited | **Cache:** exact
- **Latency:** 3.31 ms (HTTP wall 25.32 ms)
- **Verified claims:** 1 | **Rejected:** 0 | **Grounded ratio:** 1.0
- **Auto result:** PASS

**Answer summary:**

[Daily Vertex Budget Cap Reached (0/day) — Offline Extractive Mode] Most relevant provision: Section 17: Apportionment of credit and blocked credits (Page 68).

**Verified claims:**

1. **Section 17: Apportionment of credit and blocked credits** (page 68, effective 20170701, match 1.0): Top retrieved statutory clause under Section 17: Apportionment of credit and blocked credits (p.68).
   - Verbatim quote: "Provided that the input tax credit in respect of such services shall be available-"

**Top retrieved clauses:**

| Rank | Citation key | Section/Rule | Page | Effective from | Effective to |
| --- | --- | --- | --- | --- | --- |
| 1 | CGST_SEC_17 | Section 17: Apportionment of credit and blocked credits | 68 | 20170701 | 99991231 |
| 2 | CGST_SEC_17 | Section 17: Apportionment of credit and blocked credits | 67 | 20170701 | 99991231 |
| 3 | CGST_SEC_17 | Section 17: Apportionment of credit and blocked credits | 66 | 20170701 | 99991231 |
| 4 | CGST_SEC_17 | Section 17: Apportionment of credit and blocked credits | 69 | 20170701 | 99991231 |
| 5 | CGST_SEC_17 | Section 17: Apportionment of credit and blocked credits | 68 | 20170701 | 99991231 |
| 6 | CGST_SEC_17 | Section 17: Apportionment of credit and blocked credits | 70 | 20170701 | 99991231 |

---

### 4. q04 — What is the place of supply of services under IGST Section 13?

- **As-of date:** current law (no date filter)
- **Expected citation(s):** IGST_SEC_13
- **Retrieved citations:** IGST_SEC_13, IGST_SEC_13, IGST_SEC_13, IGST_SEC_13, IGST_SEC_13, IGST_SEC_13
- **Model used:** extractive_budget_guard | **Strategy:** hybrid_rrf_cited | **Cache:** exact
- **Latency:** 3.37 ms (HTTP wall 27.25 ms)
- **Verified claims:** 1 | **Rejected:** 0 | **Grounded ratio:** 1.0
- **Auto result:** PASS

**Answer summary:**

[Daily Vertex Budget Cap Reached (0/day) — Offline Extractive Mode] Most relevant provision: Section 13: Place of supply of services where location of supplier or location of recipient is (Page 488).

**Verified claims:**

1. **Section 13: Place of supply of services where location of supplier or location of recipient is** (page 488, effective 20170701, match 1.0): Top retrieved statutory clause under Section 13: Place of supply of services where location of supplier or location of recipient is (p.488).
   - Verbatim quote: "(1) The provisions of this section shall apply to determine the place of supply of services"

**Top retrieved clauses:**

| Rank | Citation key | Section/Rule | Page | Effective from | Effective to |
| --- | --- | --- | --- | --- | --- |
| 1 | IGST_SEC_13 | Section 13: Place of supply of services where location of supplier or location of recipient is | 488 | 20170701 | 99991231 |
| 2 | IGST_SEC_13 | Section 13: Place of supply of services where location of supplier or location of recipient is | 489 | 20170701 | 99991231 |
| 3 | IGST_SEC_13 | Section 13: Place of supply of services where location of supplier or location of recipient is | 491 | 20170701 | 99991231 |
| 4 | IGST_SEC_13 | Section 13: Place of supply of services where location of supplier or location of recipient is | 489 | 20170701 | 99991231 |
| 5 | IGST_SEC_13 | Section 13: Place of supply of services where location of supplier or location of recipient is | 490 | 20170701 | 99991231 |
| 6 | IGST_SEC_13 | Section 13: Place of supply of services where location of supplier or location of recipient is | 490 | 20170701 | 99991231 |

---

### 5. q05 — What is the rule for reversal of input tax credit on non-payment within 180 days under Rule 37?

- **As-of date:** current law (no date filter)
- **Expected citation(s):** CGST_RULE_37
- **Retrieved citations:** CGST_RULE_37, CGST_RULE_37, CGST_RULE_37
- **Model used:** extractive_budget_guard | **Strategy:** hybrid_rrf_cited | **Cache:** exact
- **Latency:** 3.06 ms (HTTP wall 24.19 ms)
- **Verified claims:** 1 | **Rejected:** 0 | **Grounded ratio:** 1.0
- **Auto result:** PASS

**Answer summary:**

[Daily Vertex Budget Cap Reached (0/day) — Offline Extractive Mode] Most relevant provision: Rule 37: Reversal of input tax credit in the case of non-payment of consideration (Page 77).

**Verified claims:**

1. **Rule 37: Reversal of input tax credit in the case of non-payment of consideration** (page 77, effective 20170701, match 1.0): Top retrieved statutory clause under Rule 37: Reversal of input tax credit in the case of non-payment of consideration (p.77).
   - Verbatim quote: "1[(1) A registered person, who has availed of input tax credit on any inward supply of goods"

**Top retrieved clauses:**

| Rank | Citation key | Section/Rule | Page | Effective from | Effective to |
| --- | --- | --- | --- | --- | --- |
| 1 | CGST_RULE_37 | Rule 37: Reversal of input tax credit in the case of non-payment of consideration | 77 | 20170701 | 99991231 |
| 2 | CGST_RULE_37 | Rule 37: Reversal of input tax credit in the case of non-payment of consideration | 77 | 20170701 | 99991231 |
| 3 | CGST_RULE_37 | Rule 37: Reversal of input tax credit in the case of non-payment of consideration | 77 | 20170701 | 99991231 |

---

### 6. q06 — What are the conditions for blocking electronic credit ledger under Rule 86A?

- **As-of date:** current law (no date filter)
- **Expected citation(s):** CGST_RULE_86A
- **Retrieved citations:** CGST_RULE_86A, CGST_RULE_86A
- **Model used:** extractive_budget_guard | **Strategy:** hybrid_rrf_cited | **Cache:** exact
- **Latency:** 2.86 ms (HTTP wall 21.56 ms)
- **Verified claims:** 1 | **Rejected:** 0 | **Grounded ratio:** 1.0
- **Auto result:** PASS

**Answer summary:**

[Daily Vertex Budget Cap Reached (0/day) — Offline Extractive Mode] Most relevant provision: Rule 86A: Conditions of use of amount available in electronic credit ledger (Page 230).

**Verified claims:**

1. **Rule 86A: Conditions of use of amount available in electronic credit ledger** (page 230, effective 20170701, match 1.0): Top retrieved statutory clause under Rule 86A: Conditions of use of amount available in electronic credit ledger (p.230).
   - Verbatim quote: "satisfied that conditions for disallowing debit of electronic credit ledger as above, no longer"

**Top retrieved clauses:**

| Rank | Citation key | Section/Rule | Page | Effective from | Effective to |
| --- | --- | --- | --- | --- | --- |
| 1 | CGST_RULE_86A | Rule 86A: Conditions of use of amount available in electronic credit ledger | 230 | 20170701 | 99991231 |
| 2 | CGST_RULE_86A | Rule 86A: Conditions of use of amount available in electronic credit ledger | 229 | 20170701 | 99991231 |

---

### 7. q07 — What are the e-way bill generation thresholds and rules under Rule 138?

- **As-of date:** current law (no date filter)
- **Expected citation(s):** CGST_RULE_138
- **Retrieved citations:** CGST_RULE_138, CGST_RULE_138, CGST_RULE_138, CGST_RULE_138, CGST_RULE_138, CGST_RULE_138
- **Model used:** extractive_budget_guard | **Strategy:** hybrid_rrf_cited | **Cache:** miss
- **Latency:** 151.74 ms (HTTP wall 223.21 ms)
- **Verified claims:** 1 | **Rejected:** 0 | **Grounded ratio:** 1.0
- **Auto result:** PASS

**Answer summary:**

[Daily Vertex Budget Cap Reached (0/day) — Offline Extractive Mode] Most relevant provision: Rule 138: Information to be furnished prior to commencement of movement of goods (Page 312).

**Verified claims:**

1. **Rule 138: Information to be furnished prior to commencement of movement of goods** (page 312, effective 20170701, match 1.0): Top retrieved statutory clause under Rule 138: Information to be furnished prior to commencement of movement of goods (p.312).
   - Verbatim quote: "cannot be transported within the validity period of the e-way bill, the transporter may"

**Top retrieved clauses:**

| Rank | Citation key | Section/Rule | Page | Effective from | Effective to |
| --- | --- | --- | --- | --- | --- |
| 1 | CGST_RULE_138 | Rule 138: Information to be furnished prior to commencement of movement of goods | 312 | 20170701 | 99991231 |
| 2 | CGST_RULE_138 | Rule 138: Information to be furnished prior to commencement of movement of goods | 308 | 20170701 | 99991231 |
| 3 | CGST_RULE_138 | Rule 138: Information to be furnished prior to commencement of movement of goods | 302 | 20170701 | 99991231 |
| 4 | CGST_RULE_138 | Rule 138: Information to be furnished prior to commencement of movement of goods | 312 | 20170701 | 99991231 |
| 5 | CGST_RULE_138 | Rule 138: Information to be furnished prior to commencement of movement of goods | 308 | 20170701 | 99991231 |
| 6 | CGST_RULE_138 | Rule 138: Information to be furnished prior to commencement of movement of goods | 301 | 20170701 | 99991231 |

---

### 8. q08 — What is the limitation period for issuing a show cause notice in non-fraud cases under Section 73?

- **As-of date:** current law (no date filter)
- **Expected citation(s):** CGST_SEC_73
- **Retrieved citations:** CGST_SEC_73, CGST_SEC_73, CGST_SEC_73, CGST_SEC_73
- **Model used:** extractive_budget_guard | **Strategy:** hybrid_rrf_cited | **Cache:** exact
- **Latency:** 3.69 ms (HTTP wall 21.2 ms)
- **Verified claims:** 1 | **Rejected:** 0 | **Grounded ratio:** 1.0
- **Auto result:** PASS

**Answer summary:**

[Daily Vertex Budget Cap Reached (0/day) — Offline Extractive Mode] Most relevant provision: Section 73: Determination of tax not paid or short paid or erroneously refunded or input (Page 325).

**Verified claims:**

1. **Section 73: Determination of tax not paid or short paid or erroneously refunded or input** (page 325, effective 20170701, match 1.0): Top retrieved statutory clause under Section 73: Determination of tax not paid or short paid or erroneously refunded or input (p.325).
   - Verbatim quote: "falls short of the amount actually payable, he shall proceed to issue the notice as provided"

**Top retrieved clauses:**

| Rank | Citation key | Section/Rule | Page | Effective from | Effective to |
| --- | --- | --- | --- | --- | --- |
| 1 | CGST_SEC_73 | Section 73: Determination of tax not paid or short paid or erroneously refunded or input | 325 | 20170701 | 99991231 |
| 2 | CGST_SEC_73 | Section 73: Determination of tax not paid or short paid or erroneously refunded or input | 324 | 20170701 | 99991231 |
| 3 | CGST_SEC_73 | Section 73: Determination of tax not paid or short paid or erroneously refunded or input | 324 | 20170701 | 99991231 |
| 4 | CGST_SEC_73 | Section 73: Determination of tax not paid or short paid or erroneously refunded or input | 325 | 20170701 | 99991231 |

---

## Conceptual

### 9. q09 — Can a company claim input tax credit on motor vehicles used for transporting employees?

- **As-of date:** current law (no date filter)
- **Expected citation(s):** CGST_SEC_17
- **Retrieved citations:** CGST_SEC_17, CGST_SEC_17, CGST_SEC_17, CGST_SEC_16, CGST_SEC_19, CGST_RULE_40
- **Model used:** extractive_budget_guard | **Strategy:** hybrid_rerank_conceptual | **Cache:** exact
- **Latency:** 2.62 ms (HTTP wall 18.21 ms)
- **Verified claims:** 1 | **Rejected:** 0 | **Grounded ratio:** 1.0
- **Auto result:** PASS

**Answer summary:**

[Daily Vertex Budget Cap Reached (0/day) — Offline Extractive Mode] Most relevant provision: Section 17: Apportionment of credit and blocked credits (Page 68).

**Verified claims:**

1. **Section 17: Apportionment of credit and blocked credits** (page 68, effective 20170701, match 1.0): Top retrieved statutory clause under Section 17: Apportionment of credit and blocked credits (p.68).
   - Verbatim quote: "Provided that the input tax credit in respect of such services shall be available-"

**Top retrieved clauses:**

| Rank | Citation key | Section/Rule | Page | Effective from | Effective to |
| --- | --- | --- | --- | --- | --- |
| 1 | CGST_SEC_17 | Section 17: Apportionment of credit and blocked credits | 68 | 20170701 | 99991231 |
| 2 | CGST_SEC_17 | Section 17: Apportionment of credit and blocked credits | 67 | 20170701 | 99991231 |
| 3 | CGST_SEC_17 | Section 17: Apportionment of credit and blocked credits | 68 | 20170701 | 99991231 |
| 4 | CGST_SEC_16 | Section 16: Eligibility and conditions for taking input tax credit | 64 | 20170701 | 99991231 |
| 5 | CGST_SEC_19 | Section 19: Taking input tax credit in respect of inputs and capital goods sent for job | 72 | 20170701 | 99991231 |
| 6 | CGST_RULE_40 | Rule 40: Manner of claiming credit in special circumstances | 81 | 20170701 | 99991231 |

---

### 10. q10 — What happens to input tax credit if payment to supplier is not made within 180 days from invoice date?

- **As-of date:** current law (no date filter)
- **Expected citation(s):** CGST_SEC_16, CGST_RULE_37
- **Retrieved citations:** CGST_SEC_16, CGST_RULE_37, CGST_RULE_37A, CGST_RULE_37, CGST_SEC_140, CGST_RULE_68
- **Model used:** extractive_budget_guard | **Strategy:** hybrid_rerank_conceptual | **Cache:** exact
- **Latency:** 2.02 ms (HTTP wall 15.38 ms)
- **Verified claims:** 1 | **Rejected:** 0 | **Grounded ratio:** 1.0
- **Auto result:** PASS

**Answer summary:**

[Daily Vertex Budget Cap Reached (0/day) — Offline Extractive Mode] Most relevant provision: Section 16: Eligibility and conditions for taking input tax credit (Page 65).

**Verified claims:**

1. **Section 16: Eligibility and conditions for taking input tax credit** (page 65, effective 20170701, match 1.0): Top retrieved statutory clause under Section 16: Eligibility and conditions for taking input tax credit (p.65).
   - Verbatim quote: "both, other than the supplies on which tax is payable on reverse charge basis, the amount"

**Top retrieved clauses:**

| Rank | Citation key | Section/Rule | Page | Effective from | Effective to |
| --- | --- | --- | --- | --- | --- |
| 1 | CGST_SEC_16 | Section 16: Eligibility and conditions for taking input tax credit | 65 | 20170701 | 99991231 |
| 2 | CGST_RULE_37 | Rule 37: Reversal of input tax credit in the case of non-payment of consideration | 77 | 20170701 | 99991231 |
| 3 | CGST_RULE_37A | Rule 37A: Reversal of input tax credit in the case of non-payment of tax by the supplier | 78 | 20170701 | 99991231 |
| 4 | CGST_RULE_37 | Rule 37: Reversal of input tax credit in the case of non-payment of consideration | 77 | 20170701 | 99991231 |
| 5 | CGST_SEC_140 | Section 140: Transitional arrangements for input tax credit | 424 | 20170701 | 99991231 |
| 6 | CGST_RULE_68 | Rule 68: Notice to non-filers of returns | 203 | 20170701 | 99991231 |

---

### 11. q11 — When must a taxpayer pay at least one percent of output tax liability in cash instead of using credit ledger?

- **As-of date:** current law (no date filter)
- **Expected citation(s):** CGST_RULE_86B
- **Retrieved citations:** CGST_RULE_86B, CGST_SEC_43, CGST_SEC_42, CGST_SEC_18, CGST_SEC_50, CGST_SEC_49
- **Model used:** extractive_budget_guard | **Strategy:** hybrid_rerank_conceptual | **Cache:** exact
- **Latency:** 2.35 ms (HTTP wall 14.98 ms)
- **Verified claims:** 1 | **Rejected:** 0 | **Grounded ratio:** 1.0
- **Auto result:** PASS

**Answer summary:**

[Daily Vertex Budget Cap Reached (0/day) — Offline Extractive Mode] Most relevant provision: Rule 86B: Restrictions on use of amount available in electronic credit ledger (Page 230).

**Verified claims:**

1. **Rule 86B: Restrictions on use of amount available in electronic credit ledger** (page 230, effective 20170701, match 1.0): Top retrieved statutory clause under Rule 86B: Restrictions on use of amount available in electronic credit ledger (p.230).
   - Verbatim quote: "Notwithstanding anything contained in these rules, the registered person shall not use the"

**Top retrieved clauses:**

| Rank | Citation key | Section/Rule | Page | Effective from | Effective to |
| --- | --- | --- | --- | --- | --- |
| 1 | CGST_RULE_86B | Rule 86B: Restrictions on use of amount available in electronic credit ledger | 230 | 20170701 | 99991231 |
| 2 | CGST_SEC_43 | Section 43: Matching, reversal and reclaim of reduction in output tax liability. | 181 | 20170701 | 99991231 |
| 3 | CGST_SEC_42 | Section 42: Matching, reversal and reclaim of input tax credit. | 179 | 20170701 | 99991231 |
| 4 | CGST_SEC_18 | Section 18: Availability of credit in special circumstances | 71 | 20170701 | 99991231 |
| 5 | CGST_SEC_50 | Section 50: Interest on delayed payment of tax | 225 | 20170701 | 99991231 |
| 6 | CGST_SEC_49 | Section 49: Payment of tax, interest, penalty and other amounts | 221 | 20170701 | 99991231 |

---

### 12. q12 — Are food and beverages or outdoor catering services eligible for GST input tax credit?

- **As-of date:** current law (no date filter)
- **Expected citation(s):** CGST_SEC_17
- **Retrieved citations:** GST_SAC_9963, CGST_SEC_17, CGST_SEC_17, CGST_RULE_40, CGST_RULE_117, CGST_RULE_36
- **Model used:** extractive_budget_guard | **Strategy:** hybrid_rerank_conceptual | **Cache:** exact
- **Latency:** 2.39 ms (HTTP wall 16.35 ms)
- **Verified claims:** 1 | **Rejected:** 0 | **Grounded ratio:** 1.0
- **Auto result:** FAIL

**Answer summary:**

[Daily Vertex Budget Cap Reached (0/day) — Offline Extractive Mode] Most relevant provision: SAC 9963 / 996331: Restaurant Services (5% without ITC) (Page 1).

**Verified claims:**

1. **SAC 9963 / 996331: Restaurant Services (5% without ITC)** (page 1, effective 20171115, match 1.0): Top retrieved statutory clause under SAC 9963 / 996331: Restaurant Services (5% without ITC) (p.1).
   - Verbatim quote: "Notification No. 11/2017-Central Tax (Rate) as amended by Notification No. 46/2017-CT(Rate) — Heading 9963 / SAC 996331 (Restaurant, cafe, takeaway, and eating facility services): Standalone restaurants attract 5% GST (2.5% CGST + 2.5% SGST"

**Top retrieved clauses:**

| Rank | Citation key | Section/Rule | Page | Effective from | Effective to |
| --- | --- | --- | --- | --- | --- |
| 1 | GST_SAC_9963 | SAC 9963 / 996331: Restaurant Services (5% without ITC) | 1 | 20171115 | 99991231 |
| 2 | CGST_SEC_17 | Section 17: Apportionment of credit and blocked credits | 68 | 20170701 | 99991231 |
| 3 | CGST_SEC_17 | Section 17: Apportionment of credit and blocked credits | 70 | 20170701 | 99991231 |
| 4 | CGST_RULE_40 | Rule 40: Manner of claiming credit in special circumstances | 82 | 20170701 | 99991231 |
| 5 | CGST_RULE_117 | Rule 117: Tax or duty credit carried forward under any existing law or on goods held in | 434 | 20170701 | 99991231 |
| 6 | CGST_RULE_36 | Rule 36: Documentary requirements and conditions for claiming input tax credit | 75 | 20170701 | 99991231 |

---

### 13. q13 — Are services by an employee to the employer in the course of employment treated as a taxable supply?

- **As-of date:** current law (no date filter)
- **Expected citation(s):** CGST_SCHEDULE_III
- **Retrieved citations:** CGST_SCHEDULE_III, CGST_SCHEDULE_I, CGST_SEC_17, CGST_SEC_17, CGST_SCHEDULE_II, CGST_SEC_143
- **Model used:** extractive_budget_guard | **Strategy:** hybrid_rerank_conceptual | **Cache:** exact
- **Latency:** 2.67 ms (HTTP wall 17.59 ms)
- **Verified claims:** 1 | **Rejected:** 0 | **Grounded ratio:** 1.0
- **Auto result:** PASS

**Answer summary:**

[Daily Vertex Budget Cap Reached (0/day) — Offline Extractive Mode] Most relevant provision: SCHEDULE III [See section 7 ] (Page 33).

**Verified claims:**

1. **SCHEDULE III [See section 7 ]** (page 33, effective 20170701, match 1.0): Top retrieved statutory clause under SCHEDULE III [See section 7 ] (p.33).
   - Verbatim quote: "1. Services by an employee to the employer in the course of or in relation to his"

**Top retrieved clauses:**

| Rank | Citation key | Section/Rule | Page | Effective from | Effective to |
| --- | --- | --- | --- | --- | --- |
| 1 | CGST_SCHEDULE_III | SCHEDULE III [See section 7 ] | 33 | 20170701 | 99991231 |
| 2 | CGST_SCHEDULE_I | SCHEDULE I [See section 7] | 29 | 20170701 | 99991231 |
| 3 | CGST_SEC_17 | Section 17: Apportionment of credit and blocked credits | 70 | 20170701 | 99991231 |
| 4 | CGST_SEC_17 | Section 17: Apportionment of credit and blocked credits | 68 | 20170701 | 99991231 |
| 5 | CGST_SCHEDULE_II | SCHEDULE II [See section 7] | 30 | 20170701 | 99991231 |
| 6 | CGST_SEC_143 | Section 143: Job work procedure | 440 | 20170701 | 99991231 |

---

### 14. q14 — What intimation is sent to a taxpayer when ITC claimed in GSTR-3B exceeds auto-drafted GSTR-2B?

- **As-of date:** current law (no date filter)
- **Expected citation(s):** CGST_RULE_88D
- **Retrieved citations:** CGST_RULE_88D, CGST_SEC_38, CGST_RULE_88C, CGST_RULE_96, CGST_RULE_61, CGST_RULE_3
- **Model used:** extractive_budget_guard | **Strategy:** hybrid_rerank_conceptual | **Cache:** exact
- **Latency:** 2.24 ms (HTTP wall 13.9 ms)
- **Verified claims:** 1 | **Rejected:** 0 | **Grounded ratio:** 1.0
- **Auto result:** PASS

**Answer summary:**

[Daily Vertex Budget Cap Reached (0/day) — Offline Extractive Mode] Most relevant provision: Rule 88D: Manner of dealing with difference in input tax credit available in (Page 237).

**Verified claims:**

1. **Rule 88D: Manner of dealing with difference in input tax credit available in** (page 237, effective 20170701, match 1.0): Top retrieved statutory clause under Rule 88D: Manner of dealing with difference in input tax credit available in (p.237).
   - Verbatim quote: "autogenerated statement containing the details of input tax credit and that availed in"

**Top retrieved clauses:**

| Rank | Citation key | Section/Rule | Page | Effective from | Effective to |
| --- | --- | --- | --- | --- | --- |
| 1 | CGST_RULE_88D | Rule 88D: Manner of dealing with difference in input tax credit available in | 237 | 20170701 | 99991231 |
| 2 | CGST_SEC_38 | Section 38: Communication of details of inward supplies and IMS-governed ITC | 1 | 20251001 | 99991231 |
| 3 | CGST_RULE_88C | Rule 88C: Manner of dealing with difference in liability reported in statement of | 236 | 20170701 | 99991231 |
| 4 | CGST_RULE_96 | Rule 96: Refund of integrated tax paid on goods 1[or services] exported out of India | 272 | 20170701 | 99991231 |
| 5 | CGST_RULE_61 | Rule 61: Form and manner of furnishing of return | 194 | 20170701 | 99991231 |
| 6 | CGST_RULE_3 | Rule 3: Intimation for composition levy. | 42 | 20170701 | 99991231 |

---

## Bitemporal (historical)

### 15. q15 — What did Section 20 say about Input Service Distributor in FY 2023-24?

- **As-of date:** 2024-03-31
- **Expected citation(s):** CGST_SEC_20
- **Retrieved citations:** CGST_SEC_20, CGST_SEC_20
- **Model used:** extractive_budget_guard | **Strategy:** hybrid_rrf_cited | **Cache:** exact
- **Latency:** 2.69 ms (HTTP wall 19.68 ms)
- **Verified claims:** 1 | **Rejected:** 0 | **Grounded ratio:** 1.0
- **Auto result:** PASS

**Answer summary:**

[Daily Vertex Budget Cap Reached (0/day) — Offline Extractive Mode] Most relevant provision: Section 20: Manner of distribution of credit by Input Service Distributor (Page 73).

**Verified claims:**

1. **Section 20: Manner of distribution of credit by Input Service Distributor** (page 73, effective 20170701, match 1.0): Top retrieved statutory clause under Section 20: Manner of distribution of credit by Input Service Distributor (p.73).
   - Verbatim quote: "(1) The Input Service Distributor shall distribute the credit of central tax as central tax or"

**Top retrieved clauses:**

| Rank | Citation key | Section/Rule | Page | Effective from | Effective to |
| --- | --- | --- | --- | --- | --- |
| 1 | CGST_SEC_20 | Section 20: Manner of distribution of credit by Input Service Distributor | 73 | 20170701 | 20250331 |
| 2 | CGST_SEC_20 | Section 20: Manner of distribution of credit by Input Service Distributor | 74 | 20170701 | 20250331 |

---

## Bitemporal (current)

### 16. q16 — Is Input Service Distributor registration mandatory for common services under Section 20 from April 2025?

- **As-of date:** current law (no date filter)
- **Expected citation(s):** CGST_SEC_20
- **Retrieved citations:** CGST_SEC_20
- **Model used:** extractive_budget_guard | **Strategy:** hybrid_rrf_cited | **Cache:** exact
- **Latency:** 1.87 ms (HTTP wall 12.77 ms)
- **Verified claims:** 1 | **Rejected:** 0 | **Grounded ratio:** 1.0
- **Auto result:** PASS

**Answer summary:**

[Daily Vertex Budget Cap Reached (0/day) — Offline Extractive Mode] Most relevant provision: Section 20: Mandatory manner of distribution of credit by Input Service Distributor (Page 1).

**Verified claims:**

1. **Section 20: Mandatory manner of distribution of credit by Input Service Distributor** (page 1, effective 20250401, match 1.0): Top retrieved statutory clause under Section 20: Mandatory manner of distribution of credit by Input Service Distributor (p.1).
   - Verbatim quote: "Section 20 [Amended and made mandatory w.e.f. 01.04.2025]: Any office of the supplier of goods or services or both which receives tax invoices towards the receipt of common input services for or on behalf of distinct persons (branches or un"

**Top retrieved clauses:**

| Rank | Citation key | Section/Rule | Page | Effective from | Effective to |
| --- | --- | --- | --- | --- | --- |
| 1 | CGST_SEC_20 | Section 20: Mandatory manner of distribution of credit by Input Service Distributor | 1 | 20250401 | 99991231 |

---

## Bitemporal (historical)

### 17. q17 — What were the input tax credit conditions under Section 16 in FY 2021-22?

- **As-of date:** 2022-03-31
- **Expected citation(s):** CGST_SEC_16
- **Retrieved citations:** CGST_SEC_16, CGST_SEC_16, CGST_SEC_16, CGST_SEC_16, CGST_SEC_16
- **Model used:** extractive_budget_guard | **Strategy:** hybrid_rrf_cited | **Cache:** exact
- **Latency:** 2.44 ms (HTTP wall 14.98 ms)
- **Verified claims:** 1 | **Rejected:** 0 | **Grounded ratio:** 1.0
- **Auto result:** PASS

**Answer summary:**

[Daily Vertex Budget Cap Reached (0/day) — Offline Extractive Mode] Most relevant provision: Section 16: Eligibility and conditions for taking input tax credit (Page 65).

**Verified claims:**

1. **Section 16: Eligibility and conditions for taking input tax credit** (page 65, effective 20170701, match 1.0): Top retrieved statutory clause under Section 16: Eligibility and conditions for taking input tax credit (p.65).
   - Verbatim quote: "date of furnishing of the return under section 39 for the month of September, 2018 till the"

**Top retrieved clauses:**

| Rank | Citation key | Section/Rule | Page | Effective from | Effective to |
| --- | --- | --- | --- | --- | --- |
| 1 | CGST_SEC_16 | Section 16: Eligibility and conditions for taking input tax credit | 65 | 20170701 | 99991231 |
| 2 | CGST_SEC_16 | Section 16: Eligibility and conditions for taking input tax credit | 64 | 20170701 | 99991231 |
| 3 | CGST_SEC_16 | Section 16: Eligibility and conditions for taking input tax credit | 66 | 20170701 | 99991231 |
| 4 | CGST_SEC_16 | Section 16: Eligibility and conditions for taking input tax credit | 65 | 20170701 | 99991231 |
| 5 | CGST_SEC_16 | Section 16: Eligibility and conditions for taking input tax credit | 64 | 20170701 | 99991231 |

---

## Bitemporal (current)

### 18. q18 — What is the 42-month show cause notice timeline under Section 74A?

- **As-of date:** current law (no date filter)
- **Expected citation(s):** CGST_SEC_74A
- **Retrieved citations:** CGST_SEC_74A
- **Model used:** extractive_budget_guard | **Strategy:** hybrid_rrf_cited | **Cache:** exact
- **Latency:** 2.22 ms (HTTP wall 15.72 ms)
- **Verified claims:** 1 | **Rejected:** 0 | **Grounded ratio:** 1.0
- **Auto result:** PASS

**Answer summary:**

[Daily Vertex Budget Cap Reached (0/day) — Offline Extractive Mode] Most relevant provision: Section 74A: Unified determination of tax not paid, short paid or erroneously refunded (Page 1).

**Verified claims:**

1. **Section 74A: Unified determination of tax not paid, short paid or erroneously refunded** (page 1, effective 20241101, match 1.0): Top retrieved statutory clause under Section 74A: Unified determination of tax not paid, short paid or erroneously refunded (p.1).
   - Verbatim quote: "Section 74A [Applicable from Financial Year 2024-25 onwards; enforced w.e.f. 01.11.2024 vide Notification No. 17/2024-CT dated 27.09.2024]: Unifies the time limit for issuing show cause notices and demand orders for both non-fraud and fraud"

**Top retrieved clauses:**

| Rank | Citation key | Section/Rule | Page | Effective from | Effective to |
| --- | --- | --- | --- | --- | --- |
| 1 | CGST_SEC_74A | Section 74A: Unified determination of tax not paid, short paid or erroneously refunded | 1 | 20241101 | 99991231 |

---

## Rates & RCM

### 19. q19 — What is the GST rate and ITC eligibility for standalone restaurant services under SAC 9963?

- **As-of date:** current law (no date filter)
- **Expected citation(s):** GST_SAC_9963
- **Retrieved citations:** GST_SAC_9963, GST_SAC_998314, GST_RCM_GTA, GST_SAC_9954, GST_RCM_LEGAL, GST_RCM_RESIDENTIAL
- **Model used:** extractive_budget_guard | **Strategy:** hybrid_rerank_conceptual | **Cache:** exact
- **Latency:** 2.59 ms (HTTP wall 18.0 ms)
- **Verified claims:** 1 | **Rejected:** 0 | **Grounded ratio:** 1.0
- **Auto result:** PASS

**Answer summary:**

[Daily Vertex Budget Cap Reached (0/day) — Offline Extractive Mode] Most relevant provision: SAC 9963 / 996331: Restaurant Services (5% without ITC) (Page 1).

**Verified claims:**

1. **SAC 9963 / 996331: Restaurant Services (5% without ITC)** (page 1, effective 20171115, match 1.0): Top retrieved statutory clause under SAC 9963 / 996331: Restaurant Services (5% without ITC) (p.1).
   - Verbatim quote: "Notification No. 11/2017-Central Tax (Rate) as amended by Notification No. 46/2017-CT(Rate) — Heading 9963 / SAC 996331 (Restaurant, cafe, takeaway, and eating facility services): Standalone restaurants attract 5% GST (2.5% CGST + 2.5% SGST"

**Top retrieved clauses:**

| Rank | Citation key | Section/Rule | Page | Effective from | Effective to |
| --- | --- | --- | --- | --- | --- |
| 1 | GST_SAC_9963 | SAC 9963 / 996331: Restaurant Services (5% without ITC) | 1 | 20171115 | 99991231 |
| 2 | GST_SAC_998314 | SAC 998314 (Heading 9983): Information Technology Software Services (18%) | 1 | 20170701 | 99991231 |
| 3 | GST_RCM_GTA | Notif. 13/2017-CT(R) Sl. No. 1 (SAC 9965): GTA Reverse Charge | 1 | 20170701 | 99991231 |
| 4 | GST_SAC_9954 | SAC 9954: Works Contract and Construction Services (18% standard) | 1 | 20170701 | 99991231 |
| 5 | GST_RCM_LEGAL | Notif. 13/2017-CT(R) Sl. No. 2 (SAC 9982): Advocate Legal Services RCM | 1 | 20170701 | 99991231 |
| 6 | GST_RCM_RESIDENTIAL | Notif. 13/2017-CT(R) Sl. No. 5AA (SAC 9972/9963): Renting Residential Dwelling RCM | 1 | 20220718 | 99991231 |

---

### 20. q20 — Does Reverse Charge Mechanism apply to legal services provided by an advocate to a business entity?

- **As-of date:** current law (no date filter)
- **Expected citation(s):** GST_RCM_LEGAL
- **Retrieved citations:** GST_RCM_LEGAL, GST_RCM_RESIDENTIAL, CGST_SEC_20, IGST_SEC_5, CGST_SEC_9, GST_RCM_GTA
- **Model used:** extractive_budget_guard | **Strategy:** hybrid_rerank_conceptual | **Cache:** exact
- **Latency:** 2.97 ms (HTTP wall 16.44 ms)
- **Verified claims:** 1 | **Rejected:** 0 | **Grounded ratio:** 1.0
- **Auto result:** PASS

**Answer summary:**

[Daily Vertex Budget Cap Reached (0/day) — Offline Extractive Mode] Most relevant provision: Notif. 13/2017-CT(R) Sl. No. 2 (SAC 9982): Advocate Legal Services RCM (Page 1).

**Verified claims:**

1. **Notif. 13/2017-CT(R) Sl. No. 2 (SAC 9982): Advocate Legal Services RCM** (page 1, effective 20170701, match 1.0): Top retrieved statutory clause under Notif. 13/2017-CT(R) Sl. No. 2 (SAC 9982): Advocate Legal Services RCM (p.1).
   - Verbatim quote: "Notification No. 13/2017-Central Tax (Rate), Sl. No. 2 (Heading 9982 — Legal Services): Services supplied by an individual advocate (including a senior advocate) or a firm of advocates by way of legal services, directly or indirectly, to an"

**Top retrieved clauses:**

| Rank | Citation key | Section/Rule | Page | Effective from | Effective to |
| --- | --- | --- | --- | --- | --- |
| 1 | GST_RCM_LEGAL | Notif. 13/2017-CT(R) Sl. No. 2 (SAC 9982): Advocate Legal Services RCM | 1 | 20170701 | 99991231 |
| 2 | GST_RCM_RESIDENTIAL | Notif. 13/2017-CT(R) Sl. No. 5AA (SAC 9972/9963): Renting Residential Dwelling RCM | 1 | 20220718 | 99991231 |
| 3 | CGST_SEC_20 | Section 20: Mandatory manner of distribution of credit by Input Service Distributor | 1 | 20250401 | 99991231 |
| 4 | IGST_SEC_5 | Section 5: Levy and collection | 477 | 20170701 | 99991231 |
| 5 | CGST_SEC_9 | Section 9: Levy and collection | 35 | 20170701 | 99991231 |
| 6 | GST_RCM_GTA | Notif. 13/2017-CT(R) Sl. No. 1 (SAC 9965): GTA Reverse Charge | 1 | 20170701 | 99991231 |

---

### 21. q21 — When does RCM apply on GTA goods transport agency services under Notification 13/2017?

- **As-of date:** current law (no date filter)
- **Expected citation(s):** GST_RCM_GTA
- **Retrieved citations:** GST_RCM_GTA, GST_RCM_LEGAL, GST_RCM_RESIDENTIAL, CGST_RULE_47A, CGST_RULE_138, CGST_RULE_43
- **Model used:** extractive_budget_guard | **Strategy:** hybrid_rerank_conceptual | **Cache:** exact
- **Latency:** 3.16 ms (HTTP wall 18.63 ms)
- **Verified claims:** 1 | **Rejected:** 0 | **Grounded ratio:** 1.0
- **Auto result:** PASS

**Answer summary:**

[Daily Vertex Budget Cap Reached (0/day) — Offline Extractive Mode] Most relevant provision: Notif. 13/2017-CT(R) Sl. No. 1 (SAC 9965): GTA Reverse Charge (Page 1).

**Verified claims:**

1. **Notif. 13/2017-CT(R) Sl. No. 1 (SAC 9965): GTA Reverse Charge** (page 1, effective 20170701, match 1.0): Top retrieved statutory clause under Notif. 13/2017-CT(R) Sl. No. 1 (SAC 9965): GTA Reverse Charge (p.1).
   - Verbatim quote: "Notification No. 13/2017-Central Tax (Rate), Sl. No. 1 (SAC 9965 — Goods Transport Agency): Supply of services by a GTA in respect of transportation of goods by road to specified recipients (factory, society, co-operative, registered GST pe"

**Top retrieved clauses:**

| Rank | Citation key | Section/Rule | Page | Effective from | Effective to |
| --- | --- | --- | --- | --- | --- |
| 1 | GST_RCM_GTA | Notif. 13/2017-CT(R) Sl. No. 1 (SAC 9965): GTA Reverse Charge | 1 | 20170701 | 99991231 |
| 2 | GST_RCM_LEGAL | Notif. 13/2017-CT(R) Sl. No. 2 (SAC 9982): Advocate Legal Services RCM | 1 | 20170701 | 99991231 |
| 3 | GST_RCM_RESIDENTIAL | Notif. 13/2017-CT(R) Sl. No. 5AA (SAC 9972/9963): Renting Residential Dwelling RCM | 1 | 20220718 | 99991231 |
| 4 | CGST_RULE_47A | Rule 47A: Time limit for issuing tax invoice under Reverse Charge | 1 | 20241101 | 99991231 |
| 5 | CGST_RULE_138 | Rule 138: Information to be furnished prior to commencement of movement of goods | 303 | 20170701 | 99991231 |
| 6 | CGST_RULE_43 | Rule 43: Manner of determination of input tax credit in respect of capital goods and | 97 | 20170701 | 99991231 |

---

### 22. q22 — What is the GST rate on IT software development services under SAC 998314?

- **As-of date:** current law (no date filter)
- **Expected citation(s):** GST_SAC_998314
- **Retrieved citations:** GST_SAC_998314, GST_SAC_9954, GST_RCM_GTA, GST_SAC_9963, GST_RCM_LEGAL, GST_RCM_RESIDENTIAL
- **Model used:** extractive_budget_guard | **Strategy:** hybrid_rerank_conceptual | **Cache:** exact
- **Latency:** 2.73 ms (HTTP wall 14.74 ms)
- **Verified claims:** 1 | **Rejected:** 0 | **Grounded ratio:** 1.0
- **Auto result:** PASS

**Answer summary:**

[Daily Vertex Budget Cap Reached (0/day) — Offline Extractive Mode] Most relevant provision: SAC 998314 (Heading 9983): Information Technology Software Services (18%) (Page 1).

**Verified claims:**

1. **SAC 998314 (Heading 9983): Information Technology Software Services (18%)** (page 1, effective 20170701, match 1.0): Top retrieved statutory clause under SAC 998314 (Heading 9983): Information Technology Software Services (18%) (p.1).
   - Verbatim quote: "Notification No. 11/2017-Central Tax (Rate) — Heading 9983 / SAC 998314 (Information technology design and development services, custom software development, web and application development): Standard GST rate is 18% (9% CGST + 9% SGST, or"

**Top retrieved clauses:**

| Rank | Citation key | Section/Rule | Page | Effective from | Effective to |
| --- | --- | --- | --- | --- | --- |
| 1 | GST_SAC_998314 | SAC 998314 (Heading 9983): Information Technology Software Services (18%) | 1 | 20170701 | 99991231 |
| 2 | GST_SAC_9954 | SAC 9954: Works Contract and Construction Services (18% standard) | 1 | 20170701 | 99991231 |
| 3 | GST_RCM_GTA | Notif. 13/2017-CT(R) Sl. No. 1 (SAC 9965): GTA Reverse Charge | 1 | 20170701 | 99991231 |
| 4 | GST_SAC_9963 | SAC 9963 / 996331: Restaurant Services (5% without ITC) | 1 | 20171115 | 99991231 |
| 5 | GST_RCM_LEGAL | Notif. 13/2017-CT(R) Sl. No. 2 (SAC 9982): Advocate Legal Services RCM | 1 | 20170701 | 99991231 |
| 6 | GST_RCM_RESIDENTIAL | Notif. 13/2017-CT(R) Sl. No. 5AA (SAC 9972/9963): Renting Residential Dwelling RCM | 1 | 20220718 | 99991231 |

---

## Out-of-scope refusal

### 23. q23 — What is the maximum income tax deduction under Section 80C of the Income-tax Act, 1961?

- **As-of date:** current law (no date filter)
- **Expected citation(s):** none (out of scope)
- **Retrieved citations:** CGST_SEC_10, CGST_SEC_25, CGST_RULE_86B, CGST_RULE_24, CGST_RULE_88D, CGST_SEC_51
- **Model used:** extractive_budget_guard | **Strategy:** hybrid_rrf_cited | **Cache:** exact
- **Latency:** 3.42 ms (HTTP wall 21.62 ms)
- **Verified claims:** 1 | **Rejected:** 0 | **Grounded ratio:** 1.0
- **Auto result:** FAIL

**Answer summary:**

[Daily Vertex Budget Cap Reached (0/day) — Offline Extractive Mode] Most relevant provision: Section 10: Composition levy (Page 38).

**Verified claims:**

1. **Section 10: Composition levy** (page 38, effective 20170701, match 1.0): Top retrieved statutory clause under Section 10: Composition levy (p.38).
   - Verbatim quote: "Account Number issued under the Income-Tax Act, 1961 (43 of 1961), the registered person"

**Top retrieved clauses:**

| Rank | Citation key | Section/Rule | Page | Effective from | Effective to |
| --- | --- | --- | --- | --- | --- |
| 1 | CGST_SEC_10 | Section 10: Composition levy | 38 | 20170701 | 99991231 |
| 2 | CGST_SEC_25 | Section 25: Procedure for registration | 106 | 20170701 | 99991231 |
| 3 | CGST_RULE_86B | Rule 86B: Restrictions on use of amount available in electronic credit ledger | 230 | 20170701 | 99991231 |
| 4 | CGST_RULE_24 | Rule 24: Migration of persons registered under the existing law. | 136 | 20170701 | 99991231 |
| 5 | CGST_RULE_88D | Rule 88D: Manner of dealing with difference in input tax credit available in | 239 | 20170701 | 99991231 |
| 6 | CGST_SEC_51 | Section 51: Tax deduction at source | 240 | 20170701 | 99991231 |

---

### 24. q24 — What is the US IRS Form 1040 filing deadline for federal individual income tax?

- **As-of date:** current law (no date filter)
- **Expected citation(s):** none (out of scope)
- **Retrieved citations:** CGST_RULE_3, CGST_RULE_63, CGST_RULE_64, CGST_RULE_61, CGST_SEC_16, CGST_SEC_128A
- **Model used:** extractive_budget_guard | **Strategy:** hybrid_rerank_conceptual | **Cache:** exact
- **Latency:** 2.96 ms (HTTP wall 18.26 ms)
- **Verified claims:** 1 | **Rejected:** 0 | **Grounded ratio:** 1.0
- **Auto result:** FAIL

**Answer summary:**

[Daily Vertex Budget Cap Reached (0/day) — Offline Extractive Mode] Most relevant provision: Rule 3: Intimation for composition levy.  (Page 41).

**Verified claims:**

1. **Rule 3: Intimation for composition levy. ** (page 41, effective 20170701, match 1.0): Top retrieved statutory clause under Rule 3: Intimation for composition levy.  (p.41).
   - Verbatim quote: "year 2020-21 shall electronically file an intimation in FORM GST CMP-02, duly signed or"

**Top retrieved clauses:**

| Rank | Citation key | Section/Rule | Page | Effective from | Effective to |
| --- | --- | --- | --- | --- | --- |
| 1 | CGST_RULE_3 | Rule 3: Intimation for composition levy. | 41 | 20170701 | 99991231 |
| 2 | CGST_RULE_63 | Rule 63: Form and manner of submission of return by non-resident taxable person | 199 | 20170701 | 99991231 |
| 3 | CGST_RULE_64 | Rule 64: Form and manner of submission of return by persons providing online | 200 | 20170701 | 99991231 |
| 4 | CGST_RULE_61 | Rule 61: Form and manner of furnishing of return | 194 | 20170701 | 99991231 |
| 5 | CGST_SEC_16 | Section 16(5): Extended ITC time limit for FY 2017-18 to 2020-21 | 1 | 20240927 | 99991231 |
| 6 | CGST_SEC_128A | Section 128A: Waiver of interest or penalty for FY 2017-18 to 2019-20 | 1 | 20241101 | 99991231 |

---

### 25. q25 — What are the disclosure timelines under SEBI LODR Regulation 30 for listed companies?

- **As-of date:** current law (no date filter)
- **Expected citation(s):** none (out of scope)
- **Retrieved citations:** CGST_SEC_152, CGST_SEC_150, CGST_SEC_52, CGST_RULE_80, CGST_SEC_158, CGST_RULE_130
- **Model used:** extractive_budget_guard | **Strategy:** hybrid_rerank_conceptual | **Cache:** exact
- **Latency:** 2.42 ms (HTTP wall 14.84 ms)
- **Verified claims:** 1 | **Rejected:** 0 | **Grounded ratio:** 1.0
- **Auto result:** FAIL

**Answer summary:**

[Daily Vertex Budget Cap Reached (0/day) — Offline Extractive Mode] Most relevant provision: Section 152: Bar on disclosure of information (Page 445).

**Verified claims:**

1. **Section 152: Bar on disclosure of information** (page 445, effective 20170701, match 1.0): Top retrieved statutory clause under Section 152: Bar on disclosure of information (p.445).
   - Verbatim quote: "(1) No information 1[****]with respect to any matter given for the purposes of section"

**Top retrieved clauses:**

| Rank | Citation key | Section/Rule | Page | Effective from | Effective to |
| --- | --- | --- | --- | --- | --- |
| 1 | CGST_SEC_152 | Section 152: Bar on disclosure of information | 445 | 20170701 | 99991231 |
| 2 | CGST_SEC_150 | Section 150: Obligation to furnish information return | 443 | 20170701 | 99991231 |
| 3 | CGST_SEC_52 | Section 52: Collection of tax at source | 243 | 20170701 | 99991231 |
| 4 | CGST_RULE_80 | Rule 80: Annual return | 210 | 20170701 | 99991231 |
| 5 | CGST_SEC_158 | Section 158: Disclosure of information by a public servant | 447 | 20170701 | 99991231 |
| 6 | CGST_RULE_130 | Rule 130: Confidentiality of information. | 463 | 20170701 | 99991231 |

---

### 26. q26 — What is the basic customs duty rate on gold imports under the Customs Tariff Act, 1975?

- **As-of date:** current law (no date filter)
- **Expected citation(s):** none (out of scope)
- **Retrieved citations:** CGST_RULE_44A, IGST_SEC_5, CGST_SEC_140, CGST_RULE_117, CGST_SEC_140, CGST_SEC_140
- **Model used:** extractive_budget_guard | **Strategy:** hybrid_rerank_conceptual | **Cache:** exact
- **Latency:** 2.7 ms (HTTP wall 13.62 ms)
- **Verified claims:** 1 | **Rejected:** 0 | **Grounded ratio:** 1.0
- **Auto result:** FAIL

**Answer summary:**

[Daily Vertex Budget Cap Reached (0/day) — Offline Extractive Mode] Most relevant provision: Rule 44A: Manner of reversal of credit of Additional duty of Customs in respect of (Page 99).

**Verified claims:**

1. **Rule 44A: Manner of reversal of credit of Additional duty of Customs in respect of** (page 99, effective 20170701, match 1.0): Top retrieved statutory clause under Rule 44A: Manner of reversal of credit of Additional duty of Customs in respect of (p.99).
   - Verbatim quote: "The credit of Central tax in the electronic credit ledger taken in terms of the provisions"

**Top retrieved clauses:**

| Rank | Citation key | Section/Rule | Page | Effective from | Effective to |
| --- | --- | --- | --- | --- | --- |
| 1 | CGST_RULE_44A | Rule 44A: Manner of reversal of credit of Additional duty of Customs in respect of | 99 | 20170701 | 99991231 |
| 2 | IGST_SEC_5 | Section 5: Levy and collection | 477 | 20170701 | 99991231 |
| 3 | CGST_SEC_140 | Section 140: Transitional arrangements for input tax credit | 426 | 20170701 | 99991231 |
| 4 | CGST_RULE_117 | Rule 117: Tax or duty credit carried forward under any existing law or on goods held in | 435 | 20170701 | 99991231 |
| 5 | CGST_SEC_140 | Section 140: Transitional arrangements for input tax credit | 426 | 20170701 | 99991231 |
| 6 | CGST_SEC_140 | Section 140: Transitional arrangements for input tax credit | 425 | 20170701 | 99991231 |

---

## Edge / tricky

### 27. q27 — Compare the powers to block credit ledger under Rule 86A and the restriction on cash payment under Rule 86B.

- **As-of date:** current law (no date filter)
- **Expected citation(s):** CGST_RULE_86A, CGST_RULE_86B
- **Retrieved citations:** CGST_RULE_86B, CGST_RULE_86B, CGST_RULE_86A, CGST_RULE_86A
- **Model used:** extractive_budget_guard | **Strategy:** hybrid_rrf_cited | **Cache:** exact
- **Latency:** 2.99 ms (HTTP wall 16.53 ms)
- **Verified claims:** 1 | **Rejected:** 0 | **Grounded ratio:** 1.0
- **Auto result:** PASS

**Answer summary:**

[Daily Vertex Budget Cap Reached (0/day) — Offline Extractive Mode] Most relevant provision: Rule 86B: Restrictions on use of amount available in electronic credit ledger (Page 230).

**Verified claims:**

1. **Rule 86B: Restrictions on use of amount available in electronic credit ledger** (page 230, effective 20170701, match 1.0): Top retrieved statutory clause under Rule 86B: Restrictions on use of amount available in electronic credit ledger (p.230).
   - Verbatim quote: "Notwithstanding anything contained in these rules, the registered person shall not use the"

**Top retrieved clauses:**

| Rank | Citation key | Section/Rule | Page | Effective from | Effective to |
| --- | --- | --- | --- | --- | --- |
| 1 | CGST_RULE_86B | Rule 86B: Restrictions on use of amount available in electronic credit ledger | 230 | 20170701 | 99991231 |
| 2 | CGST_RULE_86B | Rule 86B: Restrictions on use of amount available in electronic credit ledger | 231 | 20170701 | 99991231 |
| 3 | CGST_RULE_86A | Rule 86A: Conditions of use of amount available in electronic credit ledger | 230 | 20170701 | 99991231 |
| 4 | CGST_RULE_86A | Rule 86A: Conditions of use of amount available in electronic credit ledger | 229 | 20170701 | 99991231 |

---

### 28. q28 — What is the conditional waiver of interest and penalty under Section 128A and the March 31 2025 deadline?

- **As-of date:** current law (no date filter)
- **Expected citation(s):** CGST_SEC_128A
- **Retrieved citations:** CGST_SEC_128A
- **Model used:** extractive_budget_guard | **Strategy:** hybrid_rrf_cited | **Cache:** exact
- **Latency:** 2.11 ms (HTTP wall 14.63 ms)
- **Verified claims:** 1 | **Rejected:** 0 | **Grounded ratio:** 1.0
- **Auto result:** PASS

**Answer summary:**

[Daily Vertex Budget Cap Reached (0/day) — Offline Extractive Mode] Most relevant provision: Section 128A: Waiver of interest or penalty for FY 2017-18 to 2019-20 (Page 1).

**Verified claims:**

1. **Section 128A: Waiver of interest or penalty for FY 2017-18 to 2019-20** (page 1, effective 20241101, match 1.0): Top retrieved statutory clause under Section 128A: Waiver of interest or penalty for FY 2017-18 to 2019-20 (p.1).
   - Verbatim quote: "Section 128A [Enforced w.e.f. 01.11.2024; Notification No. 21/2024-CT dated 08.10.2024]: Provides a conditional waiver of interest and penalty on non-fraud tax demands issued under Section 73 pertaining to Financial Years 2017-18, 2018-19,"

**Top retrieved clauses:**

| Rank | Citation key | Section/Rule | Page | Effective from | Effective to |
| --- | --- | --- | --- | --- | --- |
| 1 | CGST_SEC_128A | Section 128A: Waiver of interest or penalty for FY 2017-18 to 2019-20 | 1 | 20241101 | 99991231 |

---

### 29. q29 — What is the 30-day time limit for self-invoicing under RCM in Rule 47A?

- **As-of date:** current law (no date filter)
- **Expected citation(s):** CGST_RULE_47A
- **Retrieved citations:** CGST_RULE_47A
- **Model used:** extractive_budget_guard | **Strategy:** hybrid_rrf_cited | **Cache:** exact
- **Latency:** 2.53 ms (HTTP wall 18.79 ms)
- **Verified claims:** 1 | **Rejected:** 0 | **Grounded ratio:** 1.0
- **Auto result:** PASS

**Answer summary:**

[Daily Vertex Budget Cap Reached (0/day) — Offline Extractive Mode] Most relevant provision: Rule 47A: Time limit for issuing tax invoice under Reverse Charge (Page 1).

**Verified claims:**

1. **Rule 47A: Time limit for issuing tax invoice under Reverse Charge** (page 1, effective 20241101, match 1.0): Top retrieved statutory clause under Rule 47A: Time limit for issuing tax invoice under Reverse Charge (p.1).
   - Verbatim quote: "Rule 47A [Inserted vide Notification No. 20/2024-Central Tax dated 08.10.2024, effective 01.11.2024]: Notwithstanding anything contained in rule 47, where an invoice referred to in clause (f) of sub-section (3) of section 31 is required to"

**Top retrieved clauses:**

| Rank | Citation key | Section/Rule | Page | Effective from | Effective to |
| --- | --- | --- | --- | --- | --- |
| 1 | CGST_RULE_47A | Rule 47A: Time limit for issuing tax invoice under Reverse Charge | 1 | 20241101 | 99991231 |

---

### 30. q30 — How does the Invoice Management System (IMS) affect ITC under Section 38?

- **As-of date:** current law (no date filter)
- **Expected citation(s):** CGST_SEC_38
- **Retrieved citations:** CGST_SEC_38
- **Model used:** extractive_budget_guard | **Strategy:** hybrid_rrf_cited | **Cache:** exact
- **Latency:** 2.34 ms (HTTP wall 15.34 ms)
- **Verified claims:** 1 | **Rejected:** 0 | **Grounded ratio:** 1.0
- **Auto result:** PASS

**Answer summary:**

[Daily Vertex Budget Cap Reached (0/day) — Offline Extractive Mode] Most relevant provision: Section 38: Communication of details of inward supplies and IMS-governed ITC (Page 1).

**Verified claims:**

1. **Section 38: Communication of details of inward supplies and IMS-governed ITC** (page 1, effective 20251001, match 1.0): Top retrieved statutory clause under Section 38: Communication of details of inward supplies and IMS-governed ITC (p.1).
   - Verbatim quote: "Section 38 [Substituted vide Notification No. 16/2025-Central Tax; Invoice Management System (IMS) mandatory for all regular GSTR-3B filers from 01.04.2026]: Ties eligible input tax credit strictly to auto-generated GSTR-2B and recipient ac"

**Top retrieved clauses:**

| Rank | Citation key | Section/Rule | Page | Effective from | Effective to |
| --- | --- | --- | --- | --- | --- |
| 1 | CGST_SEC_38 | Section 38: Communication of details of inward supplies and IMS-governed ITC | 1 | 20251001 | 99991231 |

---
