# GST Compliance Copilot — Explained in Very Simple English

> This document explains the whole project in plain, easy English. Anyone — a student, a business owner, a CA, or a developer — should be able to understand it just by reading this file.

---

## 1. What Is This Project in One Simple Sentence?

**GST Compliance Copilot is an AI helper for Indian GST law that answers tax questions using the real government law PDFs, shows you the exact paragraph highlighted in the official PDF, and even helps reply to GST notices.**

In simple words: it is like a **smart tax research assistant** that never "guesses" the law. It reads the official CGST/IGST Act, Rules, and CBIC notifications, finds the correct lines, and shows you the proof with a yellow highlight on the government PDF.

---

## 2. First, Understand the Background: What Is GST?

**GST (Goods and Services Tax)** is the tax that businesses in India pay on selling goods and services. It replaced many older taxes in 2017.

GST is governed by laws like:
- **CGST Act, 2017** (Central GST)
- **IGST Act, 2017** (Integrated GST, for inter-state trade)
- **CGST Rules, 2017** and **IGST Rules, 2017**
- **CBIC Notifications and Circulars** (these are official updates from the government)

Every business, Chartered Accountant (CA), and tax lawyer has to follow these laws. The law is huge — hundreds of pages, hundreds of sections and rules — and it **keeps changing** through new notifications from the government.

---

## 3. Why Was This Project Created?

### The Real Problems in Indian GST Compliance Today

1. **AI chatbots make up fake laws.**
   Normal AI tools like generic ChatGPT wrappers often invent "fake" section numbers, wrong rule names, or wrong penalty amounts. In tax work, even one wrong citation can cause fines, penalties, or a rejected legal reply.

2. **GST law keeps changing.**
   The government issues notifications and circulars many times a year. A rule that was true in 2021 may be completely different in 2025. For example, rules about claiming Input Tax Credit (ITC) changed many times between 2017 and 2026. Most AI systems mix old and new rules together because they do not track dates.

3. **People do not trust an answer without proof.**
   A CA or tax lawyer cannot put an AI-written paragraph into a client letter without checking the actual government PDF. They need to see the exact line, on the exact page, in the official government document.

4. **Client data is sensitive and private.**
   Tax notices contain GSTIN, PAN, names, phone numbers, and emails. Law firms do not want to send this private data to foreign AI servers that may store it or train on it. India's **DPDP Act** (Digital Personal Data Protection Act) also requires careful handling of personal data.

5. **Notice replies (Show Cause Notices) are slow and stressful.**
   When the tax department sends a notice like **DRC-01** or **ASMT-10**, the business or CA must read it, check the deadline (time limit), check if an amnesty scheme applies, find the correct law for that year, and write a proper reply. Doing this manually takes hours and is error-prone.

6. **Different firms need separation.**
   If many CA firms use the same platform, Firm A must never see Firm B's private uploads, notices, or notes. Data must be strictly separated.

**GST Compliance Copilot was created to solve all of these problems in one product.**

---

## 4. Why Do We Need This Project?

We need it because:

- **Accuracy matters more than speed in tax work.** A wrong citation can cost real money. This project checks every claim against the actual law text before showing it to the user.
- **Time is money.** Searching through 500+ pages of bare Acts, Rules, and notifications takes hours. This tool finds the right clause in milliseconds.
- **History matters.** The project tracks which law was active on which date. So you can ask, "What was the rule for FY 2021–22?" and get the answer that was correct on that date.
- **Proof builds trust.** Clicking a citation opens the official government PDF with a yellow box highlighting the exact paragraph. The user can verify with their own eyes.
- **Privacy is non-negotiable.** Personal details are hidden before any AI is called, and the AI itself runs in Mumbai (India region), not on foreign consumer servers.
- **Notices need a fast, correct reply.** The tool reads a notice, finds legal weaknesses (like expired time limits or amnesty eligibility), and drafts a reply using only verified law.
- **Multiple firms need one safe platform.** Everyone can share the same public law database, but each firm's private files, searches, and feedback stay completely separate.

---

## 5. What Was It Like Before This Project Existed?

Without this project, a CA, tax lawyer, or finance team had to:

1. **Open huge bare Act PDFs manually** (the main compilation used here is a 518-page PDF that bundles CGST Act, CGST Rules, IGST Act, IGST Rules, and Schedules together).
2. **Search with Ctrl+F for section numbers**, then scroll through notifications and circulars spread across the CBIC website.
3. **Check old vs new law by hand**, comparing footnotes and notification dates to figure out which version applied in the year being audited.
4. **Use general AI chatbots at their own risk**, which sometimes fabricated sections, confused Central and Integrated GST, or gave outdated rules.
5. **Copy-paste answers into documents without proof**, wasting time verifying every single line.
6. **Manually hide client personal data** before sharing with anyone, or simply avoid using AI tools for sensitive notices.
7. **Use separate disconnected tools** for searching law, analyzing notices, reviewing contracts, and drafting replies.

In short: work was **slow, manual, risky, and hard to verify**.

---

## 6. Who Will Use This Project? (Target Customers)

| User / Customer | Why They Use It |
| :--- | :--- |
| **Chartered Accountants (CA firms)** | To quickly check GST law while advising clients or replying to notices, with proof they can attach to client work. |
| **GST Lawyers and Tax Advocates** | To check exactly what the law said in a past financial year, useful for old disputes and appeals. |
| **In-house Finance and Tax Teams** in companies | To check things like Input Tax Credit (ITC) eligibility, cash payment rules, e-way bills, GSTR-2B matching, and vendor contract GST risks without waiting for outside help. |
| **Mid-sized Businesses and CFO offices** | To understand compliance rules, review vendor contracts, and respond to tax notices faster. |
| **Tax Consultancies / Accounting Firms** | To serve many clients from one platform while keeping each client's private documents isolated. |

---

## 7. Who Will Be Benefited?

- **CA firms and tax practitioners** — save hours of research and drafting time; answers are audit-ready with page-level proof.
- **Businesses** — less risk of GST penalties, better contract terms (like proper GST indemnity and reverse charge clauses), faster notice handling.
- **Clients of CA firms** — get faster, more accurate advice backed by actual government PDFs.
- **Lawyers** — stronger arguments because every claim is linked to the exact statutory text and amendment notification.
- **Students and learners** — can understand GST by asking plain-English questions and seeing the exact law highlighted.
- **The company/team building this product** — a B2B software product with real paying customers (CA firms, enterprises) and low operating costs because most processing happens on cheap local models and only the final summarized answer uses the cloud AI.

---

## 8. How Does the Project Work? (Step-by-Step, Very Simple)

Think of the project as a **smart library + fact-checker + legal drafting assistant**.

### Step 1: Building the Knowledge Base (One-Time Setup)

1. The code opens the big official government PDF.
2. It splits the PDF into **small legal pieces** called "clauses" — for example, one section or one rule, or part of a long section split at logical places (not in the middle of a sentence).
3. For every clause, it saves:
   - The **text** of the law
   - The **citation key** (like `CGST_SEC_16` or `CGST_RULE_86B`)
   - Which **Act or Rules** it belongs to
   - The **page number**
   - The **exact position on the page** (coordinates) so it can draw a yellow box later
   - The **date range** when this version was in force (`effective_from` and `effective_to`)
4. Each clause is converted into two types of search entries:
   - A **meaning-based fingerprint** (called an embedding) so questions can be matched by meaning, not just exact words.
   - A **keyword index** (BM25) so exact references like "Rule 86B" or "Section 16(2)(aa)" match perfectly.
5. Everything is saved in three storage systems:
   - **PostgreSQL** — the permanent, structured "law record book" (including versions and amendment history).
   - **Qdrant** — the fast "meaning search" database.
   - **Redis** — the fast temporary memory for repeated questions.

The current corpus has **843 clean clauses** from the 518-page compilation (plus 15 pack clauses and **327 footnote-derived amendment links / 342 total amendment edges** after separating footnotes from operative text), plus **2024–2026 updates** (like Section 74A, Section 128A, Rule 164, Section 16(5), mandatory ISD Section 20, IMS Section 38, Rule 67B), plus a **GST Rate & RCM notification pack**.

### Step 2: A User Asks a Question

The user opens the web page (`http://127.0.0.1:8002/`) and types a question, for example:

- `"Rule 86B restrictions"` (a cited question)
- `"Can a company claim ITC on motor vehicles for employees?"` (a plain-English conceptual question)
- Or selects an opinion date / financial year using the date picker.

### Step 3: The System Understands the Question Instantly

A small deterministic parser (no AI needed, under 1 millisecond) reads the question and detects:
- Section or Rule numbers mentioned
- Whether it is about CGST, IGST, or UTGST
- Financial year (`FY 2021-22` becomes the date `2022-03-31`) or a specific date
- The "as-of date" to use for finding which version of the law applied

### Step 4: Fast Cache Check (So Repeated Questions Are Almost Instant)

- **First check:** Has this exact question been asked before? If yes, answer comes from Redis in a few milliseconds.
- **Second check:** Has a very similar question (same meaning, same date, same citations) been asked before? If yes, reuse the result in around 40 milliseconds.

Important safety rule: similar but different sections (like "Rule 86A" vs "Rule 86B") are kept in separate cache buckets, so the system can never accidentally return one rule's answer for the other.

### Step 5: Smart Search Through the Law

- If the question names a specific Section/Rule, the system uses **hybrid search** (meaning search + keyword search) to find the exact clause fast.
- If the question is plain English without any section number, it first finds the best matching clauses, then uses a small **reranker model** to put the most relevant clause on top.
- It also looks up the **amendment graph** in PostgreSQL to attach related notification history (what changed this section and when).

### Step 6: The AI Writes an Answer — But With Strict Rules

1. The system sends ONLY the retrieved law clauses to **Google Vertex AI Gemini** (`gemini-2.5-flash`, running in Mumbai `asia-south1`), using a service account JSON key (no API key needed, no GPT/OpenAI used).
2. The AI is forced to reply in a fixed structured format: a summary plus a list of claims, where every claim must include the clause ID and a **verbatim quote** copied from the clause. The creativity setting is `0.0` (most factual mode).
3. A **deterministic verifier written in Python** then checks every claim:
   - Is the clause ID actually among the clauses retrieved for this question?
   - Does the quoted text really match the law text (allowing minor punctuation/wrapping differences)?
   - If a claim fails the check, it is **rejected and never shown**.
4. In real testing on Rule 86B, the AI produced 9 claims; the verifier approved 8 exact matches and rejected 1 ungrounded claim automatically.

### Step 7: The Answer Is Displayed With Proof

The web interface shows two panels side by side:
- **Left panel:** The answer summary, the verified claims (each with citations), cache status, latency, and strategy used.
- **Right panel:** The official government PDF, automatically jumping to the correct page and drawing a **yellow highlight box** around the exact paragraph.

The user can click any citation to see the proof. There are also **"Flag Citation / Flag Law"** buttons so users can report wrong or outdated answers, which go into a review queue.

### Step 8: Special Workflows Beyond Q&A

#### A. Show Cause Notice (SCN) Analyzer
- Upload a notice PDF (like **DRC-01** or **ASMT-10**) or paste its text.
- Personal details (GSTIN, PAN, email, phone, DIN, taxpayer name) are **hidden locally** and replaced with placeholders like `[GSTIN_1]`, `[TAXPAYER_1]` before any AI call.
- The system reads the notice and checks important statutory points, for example:
  - Is the notice time-barred under **Section 73**?
  - Is the business eligible for the **Section 128A amnesty**?
  - Can **Section 16(5)** (retrospective ITC relief) help?
  - Should **Section 74A** apply instead of old Section 73/74 for later years?
- It retrieves the correct law as of the notice's financial year, drafts a reply with verified claims, and lets you download a formatted **Microsoft Word (.docx)** reply.

#### B. Contract Auditor + Microsoft Word Add-in
- Upload a vendor contract (`.docx`, `.pdf`, or text).
- Personal details are hidden locally.
- It checks 6 common Indian B2B GST/commercial risk rules, for example:
  - Is there an ITC indemnity clause matching **Section 16(2)(aa)**?
  - Are HSN/SAC codes and GST rates clearly written?
  - Is e-invoicing / IRN mentioned (Rule 48(4))?
  - Is Reverse Charge Mechanism (RCM) liability clearly allocated?
  - Is Input Services Distributor (ISD) under Section 20 handled (mandatory from 1 April 2025)?
  - Are stamp duty and arbitration seat properly stated?
- It produces a risk score and suggested fallback clauses.
- A Microsoft Word sidebar add-in lets a lawyer or CA run the audit inside Word and insert suggested clauses into the contract with one click.
- By default this audit runs fully without AI (zero cost); using AI is optional.

#### C. Automatic CBIC / GST Council Watcher
- The system can check CBIC/GST Council portal pages and a local watch folder.
- It computes SHA-256 fingerprints of PDFs so it does not re-process the same file.
- When it finds a new notification, it extracts the notification number, effective date, and affected sections/rules, ingests the PDF, adds amendment links, and clears old caches.
- This runs with **zero AI cost**.

#### D. Multi-Tenant Security (For Firms)
- Firms log in with tokens (JWT). Each firm has its own `tenant_id`.
- PostgreSQL Row-Level Security (RLS) enforced at the database kernel level means Firm A literally cannot read Firm B's private rows.
- This was tested live: Firm A saw its own private document; Firm B saw zero of Firm A's documents, while both shared the same public GST law documents.
- Qdrant search and Redis caches are also separated per firm.
- Firms can upload their own private PDFs ("Firm Vault"), which only that firm can find or open.

#### E. Cost and Privacy Guardrails
- Only 100 AI calls are allowed per day by configurable limit, protecting a free cloud credit budget. When the limit is hit, the system falls back to a simple extractive answer without AI.
- AI runs in Google Cloud's Mumbai region (`asia-south1`) using a project service account, supporting Indian data residency.
- Most heavy work (embeddings, keyword search, reranking, PDF parsing, redaction) runs locally on the user's machine — the cloud AI is used only for the final answer summary.

#### F. Observability (Monitoring)
- A `/metrics` endpoint shows average and slow (p50/p95) response times, cache hit rates, grounding quality, and remaining daily AI call budget.
- A `/health` endpoint checks that PostgreSQL, Qdrant, and Redis are alive.

---

## 9. The Main Building Blocks (Simple Map of the Code)

| Part | Folder | What It Does in Simple Words |
| :--- | :--- | :--- |
| **API Server** | `src/gst_copilot/api/` | The front door — serves the web page and all endpoints like `/ask`, `/search`, `/scn/analyze`, `/documents/upload`, `/contracts/audit`. |
| **Web UI** | `src/gst_copilot/ui/index.html` | The side-by-side screen with question box, answer panel, and highlighted PDF viewer. |
| **Ingestion** | `src/gst_copilot/ingestion/` | Reads PDFs, splits them into legal clauses with page positions, creates embeddings, extracts amendments, parses GST rate tables, and watches for new CBIC updates. |
| **Database Models** | `src/gst_copilot/db/` | SQLAlchemy models for documents, law versions, amendment links, audit logs, feedback, sync items; Qdrant vector store wrapper. |
| **Retrieval** | `src/gst_copilot/retrieval/` | Question parser, hybrid search, adaptive reranking, exact cache, semantic cache. |
| **LLM & Verifier** | `src/gst_copilot/llm/` | Vertex AI Gemini client, strict JSON output, daily budget guard, and the Python fact-checker that verifies every claim against the PDF text. |
| **Notices** | `src/gst_copilot/notices/` | Reads SCN notices, finds legal defense points, drafts replies, exports `.docx`. |
| **Privacy** | `src/gst_copilot/privacy/redactor.py` | Locally hides GSTIN, PAN, DIN, phone, email, and names before AI sees any text. |
| **Contracts** | `src/gst_copilot/contracts/auditor.py` | Rule-based GST/commercial contract risk checker with suggested clauses. |
| **Word Add-in** | `src/gst_copilot/word_addin/` | Office.js sidebar and manifest to use the contract auditor inside Microsoft Word. |
| **Auth & Tenancy** | `src/gst_copilot/auth/tenant.py` | JWT tokens and tenant context; combined with PostgreSQL RLS for strict firm isolation. |
| **Telemetry** | `src/gst_copilot/telemetry.py` | Collects latency and quality metrics. |
| **Evaluation** | `src/gst_copilot/evals/` + `evals/` | Test question sets and runners to measure search accuracy, grounding, and out-of-scope refusals. |
| **Tests** | `tests/` | Unit tests covering parsing, redaction, bitemporal updates, multi-tenant auth, uploads, budgets, CBIC watcher, contract audit, and more. |

---

## 10. The Technology in Plain Words

- **Python 3.13 + FastAPI** — the programming language and web framework that run the server.
- **PostgreSQL** — strong, reliable database that stores the law, versions, amendment history, users, feedback, and logs.
- **Qdrant** — a specialized "meaning search" database that stores numeric fingerprints of clauses and finds relevant text quickly.
- **Redis** — a very fast temporary memory used for caching repeated questions and counting daily AI calls.
- **FastEmbed + ONNX (BAAI/bge-base-en-v1.5, Qdrant/bm25, ms-marco-MiniLM-L-6-v2)** — local machine-learning models that turn text into searchable fingerprints, perform keyword search, and rerank results. They run on the local CPU, so they are cheap and private.
- **PyMuPDF + pdfplumber** — tools to read PDF text and exact page coordinates, and to parse tables in rate notifications.
- **pdf.js** — a browser library that displays the government PDF and draws the yellow highlight boxes.
- **Google Vertex AI Gemini (gemini-2.5-flash, asia-south1 Mumbai)** — the cloud AI that writes the final summary from verified law clauses, authenticated with a service account JSON file.
- **Docker** — packages PostgreSQL, Qdrant, Redis, and the API into containers so the whole system can start with one command.
- **Alembic** — database migration tool that sets up and updates the database tables.
- **Ruff, Mypy, Pytest, GitHub Actions** — code quality checking, type checking, testing, and automated CI.
- **OpenTelemetry** — tracks timing and performance of each stage.

---

## 11. What Problems Does This Project Solve?

1. **Fake AI citations → Solved.** Every answer is retrieved from real government PDFs and checked by a Python verifier; ungrounded claims are removed.
2. **No proof → Solved.** Every claim links to the exact page and yellow bounding box in the official PDF.
3. **Old and new law mixed together → Solved.** Bitemporal versioning plus a date selector answers "what was the law on this date?".
4. **Slow research → Solved.** Hybrid retrieval plus caching gives cited answers in around 60–90 ms; repeated questions in a few milliseconds; similar questions in around 40 ms.
5. **Notifications and amendments hard to track → Solved.** 327 footnote-derived amendment links (342 total amendment edges) extracted into a queryable graph, plus a watcher that detects new CBIC PDFs and updates the system automatically.
6. **Client privacy risk → Solved.** Local PII redaction before AI calls, Indian-region AI, and no dependency on consumer AI endpoints.
7. **Notice reply burden → Solved.** Automated notice parsing, time-limit and amnesty checks, verified reply drafting, and Word export.
8. **Vendor contract GST risks → Solved.** Rule-based contract audit with suggested clauses, usable inside Microsoft Word.
9. **Firm data leakage in a shared platform → Solved.** PostgreSQL kernel-level Row-Level Security, separate Qdrant filters, and per-tenant Redis caches.
10. **Cloud AI cost explosion → Solved.** Local search/embeddings/reranking plus caching plus a daily 100-call cap with free fallback.
11. **Wrong-answer blind spot → Solved.** Human-in-the-loop feedback buttons and a review queue let practitioners flag bad citations.
12. **Out-of-scope questions (Income Tax, Companies Act, etc.) → Solved.** The system refuses to answer when the retrieved GST law does not support the question (tested at 4/4 refusals).

---

## 12. Advantages of This Project

- **Trustworthy by design:** Citation-locked answers plus a deterministic verifier plus visual PDF proof.
- **Time-aware:** Understands financial years and exhibits different law versions for different dates.
- **Fast:** Smart caching and adaptive search make common questions nearly instant.
- **Private:** Sensitive data is masked before leaving the machine; AI runs in India.
- **Complete workflow:** Question answering, notice defense, contract review, Word add-in, document vault, and regulatory update watcher in one product.
- **Enterprise-ready multi-tenancy:** Database-level isolation that was actually tested across two firms.
- **Cost-efficient:** Local ML models do the heavy lifting; cloud AI is called only for final synthesis with a daily cap.
- **Measurable quality:** Published evaluation sets (30 cited, 20 conceptual, 10 bitemporal, 16 end-to-end) show 100% recall on cited queries, 100% bitemporal accuracy, and perfect out-of-scope refusals.
- **Well engineered:** Automated tests (47), linting, type checking, migrations, CI, Docker packaging, health checks, and monitoring.
- **Extensible:** Clean separation of ingestion, retrieval, LLM, privacy, notices, contracts, and auth means new features (for example more Acts or new notice types) can be added without rewriting everything.

---

## 13. A Simple Story: How a CA Uses It in Real Life

1. A CA named Priya gets a **DRC-01 notice** from the GST department for a client for **FY 2019–20**.
2. She uploads the PDF into the Notice Analyzer.
3. The system hides the client's GSTIN, PAN, phone, and email automatically.
4. It reads the notice and warns: "Section 73 time limit may have expired" and "Section 128A amnesty may be available".
5. It retrieves the law as it existed for FY 2019–20 plus current relief provisions, and drafts a reply listing only verified legal points.
6. Priya clicks each citation, sees the exact paragraph highlighted in the official government PDF, and checks it herself.
7. She downloads the reply as a **Word file**, edits the client-specific details, and submits it.
8. Later, she uploads a vendor contract to the Contract Auditor and checks whether the GST indemnity and RCM clauses are safe; she inserts suggested clauses from the Microsoft Word add-in.
9. When she asks a question like "What is the rule for claiming ITC on employee travel?", the system answers in plain English with the relevant Section 16/17 clauses highlighted on the PDF.
10. If she notices an outdated law, she clicks **"Flag Law"** so the team can review and fix it.

---

## 14. Quick Summary Table

| Question | Simple Answer |
| :--- | :--- |
| **What is it?** | An AI-powered Indian GST law research and compliance assistant. |
| **Why was it made?** | To stop AI from inventing tax law, to prove answers with real government PDFs, to handle changing laws by date, to protect client privacy, and to speed up notice replies and contract checks. |
| **Why do we need it?** | Manual GST research is slow and risky; generic AI is untrustworthy; tax notices and contracts require accurate, verifiable citations. |
| **Who uses it?** | CA firms, tax lawyers, in-house finance/tax teams, mid-sized businesses, and consultancies. |
| **Who benefits?** | Practitioners, businesses, clients, lawyers, learners — anyone who needs correct GST compliance with proof. |
| **How does it work?** | Ingests official PDFs into clause-level records → hybrid search finds relevant clauses → local models handle meaning/keywords → cloud AI writes a strictly structured answer → Python verifier checks every quote → UI shows answer beside the official PDF with a yellow highlight. |
| **What did it replace?** | Manual PDF searching, unreliable AI guesses, manual date checking, manual PII hiding, slow notice drafting, and disconnected tools. |
| **Main advantages** | Verified citations, exact PDF proof, time-aware law versions, privacy, speed, cost control, multi-firm security, and a complete compliance workflow. |

---

## 15. Important Honest Notes

- This tool **assists** tax professionals; it does not replace a qualified CA or lawyer's final judgment.
- The AI is configured to answer only from the ingested law corpus and to refuse out-of-scope questions, but the system should be monitored and updated as new notifications arrive (the CBIC watcher and feedback loop help with this).
- The project is built to be production-capable (Docker, RLS, JWT, CI, monitoring), while the local setup uses a development token endpoint and local credentials, which should be locked down with proper identity management before real commercial deployment.

---

*This file is only a plain-English explanation of the existing project. No application code was changed.*
