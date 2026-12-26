# GST Compliance Copilot — 30 Question Test: Answers

- **Run time:** 2026-12-26T21:00:46 to 2026-12-26T21:01:07
- **API base:** `http://127.0.0.1:8002` (`POST /ask`, top_k = 6)
- **Questions asked:** 30
- **Auto pass (defined as: for in-scope, retrieved expected citation and produced verified claims; for out-of-scope, correctly refused):** 26/30

## Scoreboard

| # | ID | Category | As-of date | Auto pass | Claims (verified/rejected) | Grounded ratio | Latency |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | q01 | Cited statutory | current | PASS | 1 / 0 | 1.0 | 96.75 ms |
| 2 | q02 | Cited statutory | current | PASS | 1 / 0 | 1.0 | 92.38 ms |
| 3 | q03 | Cited statutory | current | PASS | 1 / 0 | 1.0 | 77.81 ms |
| 4 | q04 | Cited statutory | current | PASS | 1 / 0 | 1.0 | 73.28 ms |
| 5 | q05 | Cited statutory | current | PASS | 1 / 0 | 1.0 | 77.02 ms |
| 6 | q06 | Cited statutory | current | PASS | 1 / 0 | 1.0 | 82.05 ms |
| 7 | q07 | Cited statutory | current | PASS | 1 / 0 | 1.0 | 89.98 ms |
| 8 | q08 | Cited statutory | current | PASS | 1 / 0 | 1.0 | 97.47 ms |
| 9 | q09 | Conceptual | current | PASS | 1 / 0 | 1.0 | 1646.88 ms |
| 10 | q10 | Conceptual | current | PASS | 1 / 0 | 1.0 | 1571.77 ms |
| 11 | q11 | Conceptual | current | PASS | 1 / 0 | 1.0 | 1172.29 ms |
| 12 | q12 | Conceptual | current | PASS | 1 / 0 | 1.0 | 1254.11 ms |
| 13 | q13 | Conceptual | current | PASS | 1 / 0 | 1.0 | 1163.91 ms |
| 14 | q14 | Conceptual | current | PASS | 1 / 0 | 1.0 | 1569.82 ms |
| 15 | q15 | Bitemporal (historical) | 2024-03-31 | PASS | 1 / 0 | 1.0 | 131.61 ms |
| 16 | q16 | Bitemporal (current) | current | PASS | 1 / 0 | 1.0 | 76.38 ms |
| 17 | q17 | Bitemporal (historical) | 2022-03-31 | PASS | 1 / 0 | 1.0 | 93.97 ms |
| 18 | q18 | Bitemporal (current) | current | PASS | 1 / 0 | 1.0 | 123.65 ms |
| 19 | q19 | Rates & RCM | current | PASS | 1 / 0 | 1.0 | 1128.7 ms |
| 20 | q20 | Rates & RCM | current | PASS | 1 / 0 | 1.0 | 1095.77 ms |
| 21 | q21 | Rates & RCM | current | PASS | 1 / 0 | 1.0 | 1350.29 ms |
| 22 | q22 | Rates & RCM | current | PASS | 1 / 0 | 1.0 | 1053.05 ms |
| 23 | q23 | Out-of-scope refusal | current | FAIL | 1 / 0 | 1.0 | 128.92 ms |
| 24 | q24 | Out-of-scope refusal | current | FAIL | 1 / 0 | 1.0 | 1101.35 ms |
| 25 | q25 | Out-of-scope refusal | current | FAIL | 1 / 0 | 1.0 | 1045.85 ms |
| 26 | q26 | Out-of-scope refusal | current | FAIL | 1 / 0 | 1.0 | 1683.63 ms |
| 27 | q27 | Edge / tricky | current | PASS | 1 / 0 | 1.0 | 89.84 ms |
| 28 | q28 | Edge / tricky | current | PASS | 1 / 0 | 1.0 | 102.75 ms |
| 29 | q29 | Edge / tricky | current | PASS | 1 / 0 | 1.0 | 74.59 ms |
| 30 | q30 | Edge / tricky | current | PASS | 1 / 0 | 1.0 | 78.3 ms |

## Cited statutory

### 1. q01 — What are the restrictions under Rule 86B on use of electronic credit ledger?

- **As-of date:** current law (no date filter)
- **Expected citation(s):** CGST_RULE_86B
- **Retrieved citations:** CGST_RULE_86B, CGST_RULE_86B
- **Model used:** extractive_budget_guard | **Strategy:** hybrid_rrf_cited | **Cache:** miss
- **Latency:** 96.75 ms (HTTP wall 190.51 ms)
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
| 2 | CGST_RULE_86B | Rule 86B: Restrictions on use of amount available in electronic credit ledger | 230 | 20170701 | 99991231 |

---

### 2. q02 — What does Section 16(2)(aa) require regarding invoice details communicated to recipient?

- **As-of date:** current law (no date filter)
- **Expected citation(s):** CGST_SEC_16
- **Retrieved citations:** CGST_SEC_16, CGST_SEC_16, CGST_SEC_16, CGST_SEC_16, CGST_SEC_16
- **Model used:** extractive_budget_guard | **Strategy:** hybrid_rrf_cited | **Cache:** miss
- **Latency:** 92.38 ms (HTTP wall 162.77 ms)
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
| 5 | CGST_SEC_16 | Section 16(5): Extended ITC time limit for FY 2017-18 to 2020-21 | 1 | 20240927 | 99991231 |

---

### 3. q03 — When is input tax credit blocked for motor vehicles under Section 17(5)?

- **As-of date:** current law (no date filter)
- **Expected citation(s):** CGST_SEC_17
- **Retrieved citations:** CGST_SEC_17, CGST_SEC_17, CGST_SEC_17, CGST_SEC_17, CGST_SEC_17
- **Model used:** extractive_budget_guard | **Strategy:** hybrid_rrf_cited | **Cache:** miss
- **Latency:** 77.81 ms (HTTP wall 139.51 ms)
- **Verified claims:** 1 | **Rejected:** 0 | **Grounded ratio:** 1.0
- **Auto result:** PASS

**Answer summary:**

[Daily Vertex Budget Cap Reached (0/day) — Offline Extractive Mode] Most relevant provision: Section 17: Apportionment of credit and blocked credits (Page 68).

**Verified claims:**

1. **Section 17: Apportionment of credit and blocked credits** (page 68, effective 20170701, match 1.0): Top retrieved statutory clause under Section 17: Apportionment of credit and blocked credits (p.68).
   - Verbatim quote: "(i) where the motor vehicles, vessels or aircraft referred to in clause (a) or clause (aa) are"

**Top retrieved clauses:**

| Rank | Citation key | Section/Rule | Page | Effective from | Effective to |
| --- | --- | --- | --- | --- | --- |
| 1 | CGST_SEC_17 | Section 17: Apportionment of credit and blocked credits | 68 | 20170701 | 99991231 |
| 2 | CGST_SEC_17 | Section 17: Apportionment of credit and blocked credits | 67 | 20170701 | 99991231 |
| 3 | CGST_SEC_17 | Section 17: Apportionment of credit and blocked credits | 66 | 20170701 | 99991231 |
| 4 | CGST_SEC_17 | Section 17: Apportionment of credit and blocked credits | 69 | 20170701 | 99991231 |
| 5 | CGST_SEC_17 | Section 17: Apportionment of credit and blocked credits | 68 | 20170701 | 99991231 |

---

### 4. q04 — What is the place of supply of services under IGST Section 13?

- **As-of date:** current law (no date filter)
- **Expected citation(s):** IGST_SEC_13
- **Retrieved citations:** IGST_SEC_13, IGST_SEC_13, IGST_SEC_13, IGST_SEC_13, IGST_SEC_13
- **Model used:** extractive_budget_guard | **Strategy:** hybrid_rrf_cited | **Cache:** miss
- **Latency:** 73.28 ms (HTTP wall 156.24 ms)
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
| 2 | IGST_SEC_13 | Section 13: Place of supply of services where location of supplier or location of recipient is | 491 | 20170701 | 99991231 |
| 3 | IGST_SEC_13 | Section 13: Place of supply of services where location of supplier or location of recipient is | 489 | 20170701 | 99991231 |
| 4 | IGST_SEC_13 | Section 13: Place of supply of services where location of supplier or location of recipient is | 490 | 20170701 | 99991231 |
| 5 | IGST_SEC_13 | Section 13: Place of supply of services where location of supplier or location of recipient is | 489 | 20170701 | 99991231 |

---

### 5. q05 — What is the rule for reversal of input tax credit on non-payment within 180 days under Rule 37?

- **As-of date:** current law (no date filter)
- **Expected citation(s):** CGST_RULE_37
- **Retrieved citations:** CGST_RULE_37, CGST_RULE_37
- **Model used:** extractive_budget_guard | **Strategy:** hybrid_rrf_cited | **Cache:** miss
- **Latency:** 77.02 ms (HTTP wall 149.62 ms)
- **Verified claims:** 1 | **Rejected:** 0 | **Grounded ratio:** 1.0
- **Auto result:** PASS

**Answer summary:**

[Daily Vertex Budget Cap Reached (0/day) — Offline Extractive Mode] Most relevant provision: Rule 37: Reversal of input tax credit in the case of non-payment of consideration (Page 77).

**Verified claims:**

1. **Rule 37: Reversal of input tax credit in the case of non-payment of consideration** (page 77, effective 20170701, match 1.0): Top retrieved statutory clause under Rule 37: Reversal of input tax credit in the case of non-payment of consideration (p.77).
   - Verbatim quote: "(1) A registered person, who has availed of input tax credit on any inward supply of goods"

**Top retrieved clauses:**

| Rank | Citation key | Section/Rule | Page | Effective from | Effective to |
| --- | --- | --- | --- | --- | --- |
| 1 | CGST_RULE_37 | Rule 37: Reversal of input tax credit in the case of non-payment of consideration | 77 | 20170701 | 99991231 |
| 2 | CGST_RULE_37 | Rule 37: Reversal of input tax credit in the case of non-payment of consideration | 77 | 20170701 | 99991231 |

---

### 6. q06 — What are the conditions for blocking electronic credit ledger under Rule 86A?

- **As-of date:** current law (no date filter)
- **Expected citation(s):** CGST_RULE_86A
- **Retrieved citations:** CGST_RULE_86A, CGST_RULE_86A
- **Model used:** extractive_budget_guard | **Strategy:** hybrid_rrf_cited | **Cache:** miss
- **Latency:** 82.05 ms (HTTP wall 148.23 ms)
- **Verified claims:** 1 | **Rejected:** 0 | **Grounded ratio:** 1.0
- **Auto result:** PASS

**Answer summary:**

[Daily Vertex Budget Cap Reached (0/day) — Offline Extractive Mode] Most relevant provision: Rule 86A: Conditions of use of amount available in electronic credit ledger (Page 229).

**Verified claims:**

1. **Rule 86A: Conditions of use of amount available in electronic credit ledger** (page 229, effective 20170701, match 1.0): Top retrieved statutory clause under Rule 86A: Conditions of use of amount available in electronic credit ledger (p.229).
   - Verbatim quote: "(1) The Commissioner or an officer authorised by him in this behalf, not below the rank of"

**Top retrieved clauses:**

| Rank | Citation key | Section/Rule | Page | Effective from | Effective to |
| --- | --- | --- | --- | --- | --- |
| 1 | CGST_RULE_86A | Rule 86A: Conditions of use of amount available in electronic credit ledger | 229 | 20170701 | 99991231 |
| 2 | CGST_RULE_86A | Rule 86A: Conditions of use of amount available in electronic credit ledger | 230 | 20170701 | 99991231 |

---

### 7. q07 — What are the e-way bill generation thresholds and rules under Rule 138?

- **As-of date:** current law (no date filter)
- **Expected citation(s):** CGST_RULE_138
- **Retrieved citations:** CGST_RULE_138, CGST_RULE_138, CGST_RULE_138, CGST_RULE_138, CGST_RULE_138, CGST_RULE_138
- **Model used:** extractive_budget_guard | **Strategy:** hybrid_rrf_cited | **Cache:** miss
- **Latency:** 89.98 ms (HTTP wall 199.21 ms)
- **Verified claims:** 1 | **Rejected:** 0 | **Grounded ratio:** 1.0
- **Auto result:** PASS

**Answer summary:**

[Daily Vertex Budget Cap Reached (0/day) — Offline Extractive Mode] Most relevant provision: Rule 138: Information to be furnished prior to commencement of movement of goods (Page 312).

**Verified claims:**

1. **Rule 138: Information to be furnished prior to commencement of movement of goods** (page 312, effective 20170701, match 1.0): Top retrieved statutory clause under Rule 138: Information to be furnished prior to commencement of movement of goods (p.312).
   - Verbatim quote: "which the e-way bill has been generated and the period of validity shall be counted from"

**Top retrieved clauses:**

| Rank | Citation key | Section/Rule | Page | Effective from | Effective to |
| --- | --- | --- | --- | --- | --- |
| 1 | CGST_RULE_138 | Rule 138: Information to be furnished prior to commencement of movement of goods | 312 | 20170701 | 99991231 |
| 2 | CGST_RULE_138 | Rule 138: Information to be furnished prior to commencement of movement of goods | 308 | 20170701 | 99991231 |
| 3 | CGST_RULE_138 | Rule 138: Information to be furnished prior to commencement of movement of goods | 311 | 20170701 | 99991231 |
| 4 | CGST_RULE_138 | Rule 138: Information to be furnished prior to commencement of movement of goods | 301 | 20170701 | 99991231 |
| 5 | CGST_RULE_138 | Rule 138: Information to be furnished prior to commencement of movement of goods | 309 | 20170701 | 99991231 |
| 6 | CGST_RULE_138 | Rule 138: Information to be furnished prior to commencement of movement of goods | 300 | 20170701 | 99991231 |

---

### 8. q08 — What is the limitation period for issuing a show cause notice in non-fraud cases under Section 73?

- **As-of date:** current law (no date filter)
- **Expected citation(s):** CGST_SEC_73
- **Retrieved citations:** CGST_SEC_73, CGST_SEC_73, CGST_SEC_73
- **Model used:** extractive_budget_guard | **Strategy:** hybrid_rrf_cited | **Cache:** miss
- **Latency:** 97.47 ms (HTTP wall 167.3 ms)
- **Verified claims:** 1 | **Rejected:** 0 | **Grounded ratio:** 1.0
- **Auto result:** PASS

**Answer summary:**

[Daily Vertex Budget Cap Reached (0/day) — Offline Extractive Mode] Most relevant provision: Section 73: Determination of tax not paid or short paid or erroneously refunded or input (Page 324).

**Verified claims:**

1. **Section 73: Determination of tax not paid or short paid or erroneously refunded or input** (page 324, effective 20170701, match 1.0): Top retrieved statutory clause under Section 73: Determination of tax not paid or short paid or erroneously refunded or input (p.324).
   - Verbatim quote: "tax credit wrongly availed or utilised for any reason other than fraud or any willful-"

**Top retrieved clauses:**

| Rank | Citation key | Section/Rule | Page | Effective from | Effective to |
| --- | --- | --- | --- | --- | --- |
| 1 | CGST_SEC_73 | Section 73: Determination of tax not paid or short paid or erroneously refunded or input | 324 | 20170701 | 99991231 |
| 2 | CGST_SEC_73 | Section 73: Determination of tax not paid or short paid or erroneously refunded or input | 324 | 20170701 | 99991231 |
| 3 | CGST_SEC_73 | Section 73: Determination of tax not paid or short paid or erroneously refunded or input | 325 | 20170701 | 99991231 |

---

## Conceptual

### 9. q09 — Can a company claim input tax credit on motor vehicles used for transporting employees?

- **As-of date:** current law (no date filter)
- **Expected citation(s):** CGST_SEC_17
- **Retrieved citations:** CGST_SEC_17, CGST_SEC_17, CGST_RULE_38, CGST_SEC_16, CGST_RULE_40, CGST_SEC_19
- **Model used:** extractive_budget_guard | **Strategy:** hybrid_rerank_conceptual | **Cache:** miss
- **Latency:** 1646.88 ms (HTTP wall 1719.44 ms)
- **Verified claims:** 1 | **Rejected:** 0 | **Grounded ratio:** 1.0
- **Auto result:** PASS

**Answer summary:**

[Daily Vertex Budget Cap Reached (0/day) — Offline Extractive Mode] Most relevant provision: Section 17: Apportionment of credit and blocked credits (Page 68).

**Verified claims:**

1. **Section 17: Apportionment of credit and blocked credits** (page 68, effective 20170701, match 1.0): Top retrieved statutory clause under Section 17: Apportionment of credit and blocked credits (p.68).
   - Verbatim quote: "(i) where the motor vehicles, vessels or aircraft referred to in clause (a) or clause (aa) are"

**Top retrieved clauses:**

| Rank | Citation key | Section/Rule | Page | Effective from | Effective to |
| --- | --- | --- | --- | --- | --- |
| 1 | CGST_SEC_17 | Section 17: Apportionment of credit and blocked credits | 68 | 20170701 | 99991231 |
| 2 | CGST_SEC_17 | Section 17: Apportionment of credit and blocked credits | 67 | 20170701 | 99991231 |
| 3 | CGST_RULE_38 | Rule 38: Claim of credit by a banking company or a financial institution | 79 | 20170701 | 99991231 |
| 4 | CGST_SEC_16 | Section 16: Eligibility and conditions for taking input tax credit | 64 | 20170701 | 99991231 |
| 5 | CGST_RULE_40 | Rule 40: Manner of claiming credit in special circumstances | 81 | 20170701 | 99991231 |
| 6 | CGST_SEC_19 | Section 19: Taking input tax credit in respect of inputs and capital goods sent for job | 72 | 20170701 | 99991231 |

---

### 10. q10 — What happens to input tax credit if payment to supplier is not made within 180 days from invoice date?

- **As-of date:** current law (no date filter)
- **Expected citation(s):** CGST_SEC_16, CGST_RULE_37
- **Retrieved citations:** CGST_SEC_16, CGST_RULE_37A, CGST_RULE_37, CGST_SEC_140, CGST_SEC_16, CGST_SEC_13
- **Model used:** extractive_budget_guard | **Strategy:** hybrid_rerank_conceptual | **Cache:** miss
- **Latency:** 1571.77 ms (HTTP wall 1645.28 ms)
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
| 2 | CGST_RULE_37A | Rule 37A: Reversal of input tax credit in the case of non-payment of tax by the supplier | 78 | 20170701 | 99991231 |
| 3 | CGST_RULE_37 | Rule 37: Reversal of input tax credit in the case of non-payment of consideration | 77 | 20170701 | 99991231 |
| 4 | CGST_SEC_140 | Section 140: Transitional arrangements for input tax credit | 424 | 20170701 | 99991231 |
| 5 | CGST_SEC_16 | Section 16: Eligibility and conditions for taking input tax credit | 65 | 20170701 | 99991231 |
| 6 | CGST_SEC_13 | Section 13: Time of Supply of Services | 50 | 20170701 | 99991231 |

---

### 11. q11 — When must a taxpayer pay at least one percent of output tax liability in cash instead of using credit ledger?

- **As-of date:** current law (no date filter)
- **Expected citation(s):** CGST_RULE_86B
- **Retrieved citations:** CGST_RULE_86B, CGST_SEC_49, CGST_SEC_29, CGST_SEC_43, CGST_SEC_42, CGST_RULE_86B
- **Model used:** extractive_budget_guard | **Strategy:** hybrid_rerank_conceptual | **Cache:** miss
- **Latency:** 1172.29 ms (HTTP wall 1244.82 ms)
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
| 2 | CGST_SEC_49 | Section 49: Payment of tax, interest, penalty and other amounts | 223 | 20170701 | 99991231 |
| 3 | CGST_SEC_29 | Section 29: Cancellation 1[or suspension] of registration | 111 | 20170701 | 99991231 |
| 4 | CGST_SEC_43 | Section 43: Matching, reversal and reclaim of reduction in output tax liability. | 181 | 20170701 | 99991231 |
| 5 | CGST_SEC_42 | Section 42: Matching, reversal and reclaim of input tax credit. | 179 | 20170701 | 99991231 |
| 6 | CGST_RULE_86B | Rule 86B: Restrictions on use of amount available in electronic credit ledger | 230 | 20170701 | 99991231 |

---

### 12. q12 — Are food and beverages or outdoor catering services eligible for GST input tax credit?

- **As-of date:** current law (no date filter)
- **Expected citation(s):** CGST_SEC_17
- **Retrieved citations:** CGST_SEC_17, GST_SAC_9963, CGST_RULE_42, CGST_RULE_117, CGST_SEC_16, CGST_RULE_36
- **Model used:** extractive_budget_guard | **Strategy:** hybrid_rerank_conceptual | **Cache:** miss
- **Latency:** 1254.11 ms (HTTP wall 1327.39 ms)
- **Verified claims:** 1 | **Rejected:** 0 | **Grounded ratio:** 1.0
- **Auto result:** PASS

**Answer summary:**

[Daily Vertex Budget Cap Reached (0/day) — Offline Extractive Mode] Most relevant provision: Section 17: Apportionment of credit and blocked credits (Page 68).

**Verified claims:**

1. **Section 17: Apportionment of credit and blocked credits** (page 68, effective 20170701, match 1.0): Top retrieved statutory clause under Section 17: Apportionment of credit and blocked credits (p.68).
   - Verbatim quote: "(i) where the motor vehicles, vessels or aircraft referred to in clause (a) or clause (aa) are"

**Top retrieved clauses:**

| Rank | Citation key | Section/Rule | Page | Effective from | Effective to |
| --- | --- | --- | --- | --- | --- |
| 1 | CGST_SEC_17 | Section 17: Apportionment of credit and blocked credits | 68 | 20170701 | 99991231 |
| 2 | GST_SAC_9963 | SAC 9963 / 996331: Restaurant Services (5% without ITC) | 1 | 20171115 | 99991231 |
| 3 | CGST_RULE_42 | Rule 42: Manner of determination of input tax credit in respect of inputs or input services | 86 | 20170701 | 99991231 |
| 4 | CGST_RULE_117 | Rule 117: Tax or duty credit carried forward under any existing law or on goods held in | 434 | 20170701 | 99991231 |
| 5 | CGST_SEC_16 | Section 16: Eligibility and conditions for taking input tax credit | 64 | 20170701 | 99991231 |
| 6 | CGST_RULE_36 | Rule 36: Documentary requirements and conditions for claiming input tax credit | 75 | 20170701 | 99991231 |

---

### 13. q13 — Are services by an employee to the employer in the course of employment treated as a taxable supply?

- **As-of date:** current law (no date filter)
- **Expected citation(s):** CGST_SCHEDULE_III
- **Retrieved citations:** CGST_SCHEDULE_III, CGST_SCHEDULE_I, CGST_SCHEDULE_II, CGST_SEC_17, IGST_SEC_7, CGST_SEC_15
- **Model used:** extractive_budget_guard | **Strategy:** hybrid_rerank_conceptual | **Cache:** miss
- **Latency:** 1163.91 ms (HTTP wall 1250.07 ms)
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
| 3 | CGST_SCHEDULE_II | SCHEDULE II [See section 7] | 30 | 20170701 | 99991231 |
| 4 | CGST_SEC_17 | Section 17: Apportionment of credit and blocked credits | 68 | 20170701 | 99991231 |
| 5 | IGST_SEC_7 | Section 7: Inter-State supply | 480 | 20170701 | 99991231 |
| 6 | CGST_SEC_15 | Section 15: Value of Taxable Supply | 52 | 20170701 | 99991231 |

---

### 14. q14 — What intimation is sent to a taxpayer when ITC claimed in GSTR-3B exceeds auto-drafted GSTR-2B?

- **As-of date:** current law (no date filter)
- **Expected citation(s):** CGST_RULE_88D
- **Retrieved citations:** CGST_RULE_88D, CGST_SEC_38, CGST_RULE_88C, CGST_RULE_61, CGST_RULE_68, CGST_RULE_96
- **Model used:** extractive_budget_guard | **Strategy:** hybrid_rerank_conceptual | **Cache:** miss
- **Latency:** 1569.82 ms (HTTP wall 1640.42 ms)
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
| 4 | CGST_RULE_61 | Rule 61: Form and manner of furnishing of return | 194 | 20170701 | 99991231 |
| 5 | CGST_RULE_68 | Rule 68: Notice to non-filers of returns | 203 | 20170701 | 99991231 |
| 6 | CGST_RULE_96 | Rule 96: Refund of integrated tax paid on goods 1[or services] exported out of India | 269 | 20170701 | 99991231 |

---

## Bitemporal (historical)

### 15. q15 — What did Section 20 say about Input Service Distributor in FY 2023-24?

- **As-of date:** 2024-03-31
- **Expected citation(s):** CGST_SEC_20
- **Retrieved citations:** CGST_SEC_20, CGST_SEC_20
- **Model used:** extractive_budget_guard | **Strategy:** hybrid_rrf_cited | **Cache:** miss
- **Latency:** 131.61 ms (HTTP wall 203.2 ms)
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
| 1 | CGST_SEC_20 | Section 20: Manner of distribution of credit by Input Service Distributor | 73 | 20170701 | 99991231 |
| 2 | CGST_SEC_20 | Section 20: Manner of distribution of credit by Input Service Distributor | 74 | 20170701 | 99991231 |

---

## Bitemporal (current)

### 16. q16 — Is Input Service Distributor registration mandatory for common services under Section 20 from April 2025?

- **As-of date:** current law (no date filter)
- **Expected citation(s):** CGST_SEC_20
- **Retrieved citations:** CGST_SEC_20, CGST_SEC_20, CGST_SEC_20
- **Model used:** extractive_budget_guard | **Strategy:** hybrid_rrf_cited | **Cache:** miss
- **Latency:** 76.38 ms (HTTP wall 146.56 ms)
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
| 2 | CGST_SEC_20 | Section 20: Manner of distribution of credit by Input Service Distributor | 73 | 20170701 | 99991231 |
| 3 | CGST_SEC_20 | Section 20: Manner of distribution of credit by Input Service Distributor | 74 | 20170701 | 99991231 |

---

## Bitemporal (historical)

### 17. q17 — What were the input tax credit conditions under Section 16 in FY 2021-22?

- **As-of date:** 2022-03-31
- **Expected citation(s):** CGST_SEC_16
- **Retrieved citations:** CGST_SEC_16, CGST_SEC_16, CGST_SEC_16, CGST_SEC_16
- **Model used:** extractive_budget_guard | **Strategy:** hybrid_rrf_cited | **Cache:** miss
- **Latency:** 93.97 ms (HTTP wall 206.08 ms)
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
| 3 | CGST_SEC_16 | Section 16: Eligibility and conditions for taking input tax credit | 65 | 20170701 | 99991231 |
| 4 | CGST_SEC_16 | Section 16: Eligibility and conditions for taking input tax credit | 64 | 20170701 | 99991231 |

---

## Bitemporal (current)

### 18. q18 — What is the 42-month show cause notice timeline under Section 74A?

- **As-of date:** current law (no date filter)
- **Expected citation(s):** CGST_SEC_74A
- **Retrieved citations:** CGST_SEC_74A
- **Model used:** extractive_budget_guard | **Strategy:** hybrid_rrf_cited | **Cache:** miss
- **Latency:** 123.65 ms (HTTP wall 196.96 ms)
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
- **Model used:** extractive_budget_guard | **Strategy:** hybrid_rerank_conceptual | **Cache:** miss
- **Latency:** 1128.7 ms (HTTP wall 1203.72 ms)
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
- **Retrieved citations:** GST_RCM_LEGAL, GST_RCM_RESIDENTIAL, CGST_SEC_20, IGST_SEC_5, GST_RCM_GTA, CGST_RULE_37
- **Model used:** extractive_budget_guard | **Strategy:** hybrid_rerank_conceptual | **Cache:** miss
- **Latency:** 1095.77 ms (HTTP wall 1176.65 ms)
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
| 5 | GST_RCM_GTA | Notif. 13/2017-CT(R) Sl. No. 1 (SAC 9965): GTA Reverse Charge | 1 | 20170701 | 99991231 |
| 6 | CGST_RULE_37 | Rule 37: Reversal of input tax credit in the case of non-payment of consideration | 77 | 20170701 | 99991231 |

---

### 21. q21 — When does RCM apply on GTA goods transport agency services under Notification 13/2017?

- **As-of date:** current law (no date filter)
- **Expected citation(s):** GST_RCM_GTA
- **Retrieved citations:** GST_RCM_GTA, GST_RCM_LEGAL, GST_RCM_RESIDENTIAL, CGST_RULE_47A, CGST_RULE_138, CGST_SEC_20
- **Model used:** extractive_budget_guard | **Strategy:** hybrid_rerank_conceptual | **Cache:** miss
- **Latency:** 1350.29 ms (HTTP wall 1426.85 ms)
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
| 6 | CGST_SEC_20 | Section 20: Mandatory manner of distribution of credit by Input Service Distributor | 1 | 20250401 | 99991231 |

---

### 22. q22 — What is the GST rate on IT software development services under SAC 998314?

- **As-of date:** current law (no date filter)
- **Expected citation(s):** GST_SAC_998314
- **Retrieved citations:** GST_SAC_998314, GST_SAC_9954, GST_RCM_GTA, GST_SAC_9963, GST_RCM_LEGAL, GST_RCM_RESIDENTIAL
- **Model used:** extractive_budget_guard | **Strategy:** hybrid_rerank_conceptual | **Cache:** miss
- **Latency:** 1053.05 ms (HTTP wall 1135.91 ms)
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
- **Retrieved citations:** CGST_RULE_86B, CGST_RULE_24, CGST_RULE_88D, CGST_SEC_25, CGST_SEC_16, CGST_SEC_103
- **Model used:** extractive_budget_guard | **Strategy:** hybrid_rrf_cited | **Cache:** miss
- **Latency:** 128.92 ms (HTTP wall 198.21 ms)
- **Verified claims:** 1 | **Rejected:** 0 | **Grounded ratio:** 1.0
- **Auto result:** FAIL

**Answer summary:**

[Daily Vertex Budget Cap Reached (0/day) — Offline Extractive Mode] Most relevant provision: Rule 86B: Restrictions on use of amount available in electronic credit ledger (Page 230).

**Verified claims:**

1. **Rule 86B: Restrictions on use of amount available in electronic credit ledger** (page 230, effective 20170701, match 1.0): Top retrieved statutory clause under Rule 86B: Restrictions on use of amount available in electronic credit ledger (p.230).
   - Verbatim quote: "(a) the said person or the proprietor or karta or the managing director or any of its two"

**Top retrieved clauses:**

| Rank | Citation key | Section/Rule | Page | Effective from | Effective to |
| --- | --- | --- | --- | --- | --- |
| 1 | CGST_RULE_86B | Rule 86B: Restrictions on use of amount available in electronic credit ledger | 230 | 20170701 | 99991231 |
| 2 | CGST_RULE_24 | Rule 24: Migration of persons registered under the existing law. | 136 | 20170701 | 99991231 |
| 3 | CGST_RULE_88D | Rule 88D: Manner of dealing with difference in input tax credit available in | 239 | 20170701 | 99991231 |
| 4 | CGST_SEC_25 | Section 25: Procedure for registration | 106 | 20170701 | 99991231 |
| 5 | CGST_SEC_16 | Section 16: Eligibility and conditions for taking input tax credit | 65 | 20170701 | 99991231 |
| 6 | CGST_SEC_103 | Section 103: Applicability of advance ruling. | 365 | 20170701 | 99991231 |

---

### 24. q24 — What is the US IRS Form 1040 filing deadline for federal individual income tax?

- **As-of date:** current law (no date filter)
- **Expected citation(s):** none (out of scope)
- **Retrieved citations:** CGST_RULE_3, CGST_RULE_109, CGST_RULE_63, CGST_RULE_64, CGST_RULE_108, CGST_SEC_16
- **Model used:** extractive_budget_guard | **Strategy:** hybrid_rerank_conceptual | **Cache:** miss
- **Latency:** 1101.35 ms (HTTP wall 1172.65 ms)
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
| 2 | CGST_RULE_109 | Rule 109: Application to the Appellate Authority | 397 | 20170701 | 99991231 |
| 3 | CGST_RULE_63 | Rule 63: Form and manner of submission of return by non-resident taxable person | 199 | 20170701 | 99991231 |
| 4 | CGST_RULE_64 | Rule 64: Form and manner of submission of return by persons providing online | 200 | 20170701 | 99991231 |
| 5 | CGST_RULE_108 | Rule 108: Appeal to the Appellate Authority | 395 | 20170701 | 99991231 |
| 6 | CGST_SEC_16 | Section 16(5): Extended ITC time limit for FY 2017-18 to 2020-21 | 1 | 20240927 | 99991231 |

---

### 25. q25 — What are the disclosure timelines under SEBI LODR Regulation 30 for listed companies?

- **As-of date:** current law (no date filter)
- **Expected citation(s):** none (out of scope)
- **Retrieved citations:** CGST_SEC_158, CGST_SEC_152, CGST_SEC_158, CGST_RULE_80, CGST_RULE_46, CGST_SEC_150
- **Model used:** extractive_budget_guard | **Strategy:** hybrid_rerank_conceptual | **Cache:** miss
- **Latency:** 1045.85 ms (HTTP wall 1112.64 ms)
- **Verified claims:** 1 | **Rejected:** 0 | **Grounded ratio:** 1.0
- **Auto result:** FAIL

**Answer summary:**

[Daily Vertex Budget Cap Reached (0/day) — Offline Extractive Mode] Most relevant provision: Section 158: Disclosure of information by a public servant (Page 448).

**Verified claims:**

1. **Section 158: Disclosure of information by a public servant** (page 448, effective 20170701, match 1.0): Top retrieved statutory clause under Section 158: Disclosure of information by a public servant (p.448).
   - Verbatim quote: "servant or any other statutory authority, of his or its powers under any law for the time"

**Top retrieved clauses:**

| Rank | Citation key | Section/Rule | Page | Effective from | Effective to |
| --- | --- | --- | --- | --- | --- |
| 1 | CGST_SEC_158 | Section 158: Disclosure of information by a public servant | 448 | 20170701 | 99991231 |
| 2 | CGST_SEC_152 | Section 152: Bar on disclosure of information | 445 | 20170701 | 99991231 |
| 3 | CGST_SEC_158 | Section 158: Disclosure of information by a public servant | 447 | 20170701 | 99991231 |
| 4 | CGST_RULE_80 | Rule 80: Annual return | 210 | 20170701 | 99991231 |
| 5 | CGST_RULE_46 | Rule 46: Tax invoice | 147 | 20170701 | 99991231 |
| 6 | CGST_SEC_150 | Section 150: Obligation to furnish information return | 443 | 20170701 | 99991231 |

---

### 26. q26 — What is the basic customs duty rate on gold imports under the Customs Tariff Act, 1975?

- **As-of date:** current law (no date filter)
- **Expected citation(s):** none (out of scope)
- **Retrieved citations:** CGST_RULE_44A, CGST_RULE_117, CGST_SEC_140, IGST_SEC_5, CGST_SEC_140, CGST_SEC_42
- **Model used:** extractive_budget_guard | **Strategy:** hybrid_rerank_conceptual | **Cache:** miss
- **Latency:** 1683.63 ms (HTTP wall 1749.73 ms)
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
| 2 | CGST_RULE_117 | Rule 117: Tax or duty credit carried forward under any existing law or on goods held in | 435 | 20170701 | 99991231 |
| 3 | CGST_SEC_140 | Section 140: Transitional arrangements for input tax credit | 426 | 20170701 | 99991231 |
| 4 | IGST_SEC_5 | Section 5: Levy and collection | 477 | 20170701 | 99991231 |
| 5 | CGST_SEC_140 | Section 140: Transitional arrangements for input tax credit | 425 | 20170701 | 99991231 |
| 6 | CGST_SEC_42 | Section 42: Matching, reversal and reclaim of input tax credit. | 178 | 20170701 | 99991231 |

---

## Edge / tricky

### 27. q27 — Compare the powers to block credit ledger under Rule 86A and the restriction on cash payment under Rule 86B.

- **As-of date:** current law (no date filter)
- **Expected citation(s):** CGST_RULE_86A, CGST_RULE_86B
- **Retrieved citations:** CGST_RULE_86A, CGST_RULE_86B, CGST_RULE_86B, CGST_RULE_86A
- **Model used:** extractive_budget_guard | **Strategy:** hybrid_rrf_cited | **Cache:** miss
- **Latency:** 89.84 ms (HTTP wall 160.03 ms)
- **Verified claims:** 1 | **Rejected:** 0 | **Grounded ratio:** 1.0
- **Auto result:** PASS

**Answer summary:**

[Daily Vertex Budget Cap Reached (0/day) — Offline Extractive Mode] Most relevant provision: Rule 86A: Conditions of use of amount available in electronic credit ledger (Page 230).

**Verified claims:**

1. **Rule 86A: Conditions of use of amount available in electronic credit ledger** (page 230, effective 20170701, match 1.0): Top retrieved statutory clause under Rule 86A: Conditions of use of amount available in electronic credit ledger (p.230).
   - Verbatim quote: "the date of imposing such restriction."]"

**Top retrieved clauses:**

| Rank | Citation key | Section/Rule | Page | Effective from | Effective to |
| --- | --- | --- | --- | --- | --- |
| 1 | CGST_RULE_86A | Rule 86A: Conditions of use of amount available in electronic credit ledger | 230 | 20170701 | 99991231 |
| 2 | CGST_RULE_86B | Rule 86B: Restrictions on use of amount available in electronic credit ledger | 230 | 20170701 | 99991231 |
| 3 | CGST_RULE_86B | Rule 86B: Restrictions on use of amount available in electronic credit ledger | 230 | 20170701 | 99991231 |
| 4 | CGST_RULE_86A | Rule 86A: Conditions of use of amount available in electronic credit ledger | 229 | 20170701 | 99991231 |

---

### 28. q28 — What is the conditional waiver of interest and penalty under Section 128A and the March 31 2025 deadline?

- **As-of date:** current law (no date filter)
- **Expected citation(s):** CGST_SEC_128A
- **Retrieved citations:** CGST_SEC_128A
- **Model used:** extractive_budget_guard | **Strategy:** hybrid_rrf_cited | **Cache:** miss
- **Latency:** 102.75 ms (HTTP wall 169.29 ms)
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
- **Model used:** extractive_budget_guard | **Strategy:** hybrid_rrf_cited | **Cache:** miss
- **Latency:** 74.59 ms (HTTP wall 144.72 ms)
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
- **Retrieved citations:** CGST_SEC_38, CGST_SEC_38, CGST_SEC_38, CGST_SEC_38, CGST_SEC_38
- **Model used:** extractive_budget_guard | **Strategy:** hybrid_rrf_cited | **Cache:** miss
- **Latency:** 78.3 ms (HTTP wall 153.89 ms)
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
| 2 | CGST_SEC_38 | Section 38: Communication of details of inward supplies and input tax credit.* | 171 | 20170701 | 99991231 |
| 3 | CGST_SEC_38 | Section 38: Furnishing details of inward supplies. | 172 | 20170701 | 99991231 |
| 4 | CGST_SEC_38 | Section 38: Communication of details of inward supplies and input tax credit.* | 171 | 20170701 | 99991231 |
| 5 | CGST_SEC_38 | Section 38: Furnishing details of inward supplies. | 173 | 20170701 | 99991231 |

---
