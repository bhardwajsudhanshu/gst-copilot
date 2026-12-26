# GST Compliance Copilot — Product, Business & Pitch Guide

> **One-Line Pitch:** A **bitemporal, citation-locked Indian GST Copilot** that audits tax questions against exact **CGST/IGST Acts, Rules, and CBIC Notifications**, proves every claim with a **clickable yellow bounding box inside the official government PDF**, and tracks **which law applied in which Financial Year (`FY`)**.

---

## 1. What This Project Is About

**GST Compliance Copilot** is an Indian vertical legal and regulatory AI platform focused on **Goods & Services Tax (GST)** compliance (`CGST Act 2017`, `CGST Rules 2017`, `IGST Act 2017`, `IGST Rules 2017`, Schedules, and CBIC Notifications/Circulars).

Unlike generic AI chatbots that guess statutory text from memory, GST Compliance Copilot is engineered from the ground up as a **verifiable compliance research engine**:
1. Every answer is retrieved from **versioned Indian statutory PDFs**, never from parametric LLM memory.
2. Every legal claim is **deterministically verified in Python** against the exact retrieved clause and verbatim quote before reaching the user.
3. **Every verified claim links directly to the exact page and pixel coordinates (`[nx0, ny0, nx1, ny1]`)** inside the source PDF, rendered side-by-side via `pdf.js`.
4. **Every provision is bitemporal (`effective_from`, `effective_to`, `is_current`)**, including **2024–2026 updates** (`Section 74A`, `Section 128A`, `Rule 164`, `Rule 47A`, `Section 16(5)`, mandatory `ISD Section 20`, `IMS Section 38`, `Rule 67B`), with a point-in-time Financial Year selector (`as_of_date`).
5. **Show Cause Notice (`DRC-01` / `ASMT-10`) Defense Pipeline with Local DPDP PII Redaction:** Automatically masks taxpayer `GSTIN`, `PAN`, `DIN`, names, phone, and email locally before Vertex AI calls, runs statutory time-bar & amnesty checks, and drafts a citation-locked reply.
6. **Multi-Tenant Enterprise Isolation:** Stateless HS256 JWT auth, PostgreSQL kernel Row-Level Security (`RLS`), Qdrant `tenant_id` filtering, and tenant-partitioned Redis caches.

---

## 2. Why We Built This Project

### The Real-World Problem in Indian Tax & Compliance
1. **Hallucinated Sections & Fake Citations:** General-purpose LLMs (ChatGPT, Claude, generic wrappers) routinely invent non-existent sub-sections, mix up CGST vs IGST Rules, or state wrong monetary thresholds/time limits. In tax compliance and litigation, a single wrong citation can trigger penalties or invalid Show Cause Notice (SCN) replies.
2. **Laws Mutate Continuously via Notifications:** GST law has changed through hundreds of CBIC Notifications, Circulars, and Finance Acts since July 2017. A CA auditing **FY 2021–22** cannot rely on **2024–2026** rules (for example, `Section 16(2)(aa)` GSTR-2B matching, `Rule 86B` 1% cash restriction, or `Rule 36(4)` thresholds). Flat vector databases mix old and new versions together.
3. **Zero Trust Without Primary Source Proof:** Chartered Accountants (CAs), tax advocates, and CFO teams will never blindly copy-paste an AI summary into a client opinion or DRC-01 reply. They need to **click the citation and see the highlighted paragraph in the official government PDF** immediately.
4. **Enterprise Privacy & Indian Data Residency (DPDP Act):** Law firms and accounting practices refuse to upload sensitive client notices or contracts to consumer AI endpoints that train on user data or store data outside India.

### The Dual Objective (Startup Pitch + Big Tech Engineering Proof)
This project was designed with strict systems discipline so it serves two goals simultaneously:
- **Commercial Pitch (B2B Vertical AI SaaS):** Solves a high-willingness-to-pay workflow for Indian CA firms, tax consultancies, and mid-market enterprises, with clear path to **GCP Mumbai (`asia-south1`) Zero Data Retention** when onboarding paying clients.
- **Google / Microsoft Engineering Signal:** Instead of wrapping LangChain around a basic vector DB, every layer solves a real systems or ML bottleneck—verified with **30-cited + 20-conceptual ablation benchmarks**, **`p50`/`p95` OpenTelemetry latency waterfalls**, **bitemporal SQL + vector versioning**, and **deterministic post-generation verification**.

---

## 3. Who Will Use This Product (Target Personas & Buyers)

| Persona | Pain Point Today | How GST Compliance Copilot Helps |
| :--- | :--- | :--- |
| **Chartered Accountants (CA Firms)** | Spend hours cross-checking Bare Acts, Rules, and scattered CBIC PDFs while drafting client opinions or responding to ASMT-10 / DRC-01 notices. | Instant citation-locked answers with linked CBIC Notifications and one-click PDF proof down to the exact clause box. |
| **In-House Tax & Finance Teams (Mid-Market Enterprises)** | Frequent mistakes on ITC eligibility (`Section 16`, `Section 17(5)` blocked credits), `Rule 86B` cash payment rules, `Rule 88D` GSTR-2B mismatches, and e-way bills (`Rule 138`). | Fast self-serve statutory verification with exact FY awareness and immutable audit logs (`query_audit_logs`). |
| **GST Litigators & Tax Advocates** | Need exact effective dates for historical tax periods (`FY 2017–18` to `FY 2023–24`) when contesting retrospective vs prospective notifications. | Point-in-time (`YYYYMMDD`) query routing and `AmendmentEdge` graph linking every section/rule to its amending notifications. |

---

## 4. What Problems It Already Solved (Product + Engineering Wins)

### A. Problems Solved for Users
- **Exact Citation + Conceptual Discovery:** Handles both exact statutory lookups (*"Rule 86B restrictions"*) and plain-English conceptual questions (*"Must a taxpayer pay 1% in cash if monthly turnover exceeds 50 lakhs?"*).
- **Verifiable Grounding (`grounded_ratio`):** In live Vertex AI (`gemini-2.5-flash`, `asia-south1`) verification on `Rule 86B`, our deterministic verifier validated **8 claims at 100% verbatim match (`score=1.0`) across pages 230–231** and automatically **caught and rejected 1 ungrounded claim** before display.
- **Instant Source Streaming + Sub-50ms Cached Repeats:** SSE streaming (`/ask/stream`) renders verified PDF clauses and bounding-box highlights immediately while Vertex AI synthesizes the summary; exact Redis cache hits return in **~1–8 ms**, and paraphrased semantic cache hits return in **~42 ms**.
- **342 CBIC Amendment Links Mapped Automatically (327 footnote-derived + 15 bitemporal pack edges):** Extracted official bare-act amendment footnotes (`Substituted / Inserted / Omitted w.e.f. ... vide Notification No. ...`) into a queryable PostgreSQL regulatory graph (`GET /amendments/{citation_key}`), plus applied **9 post–May 2024 updates (2024–2026)** via bitemporal superseding.
- **Automated DRC-01 / ASMT-10 Notice Analyzer (`POST /scn/analyze`):** On a synthetic `FY 2019-20` `DRC-01` PDF upload, redacted **5 PII entities (`GSTIN`, `PAN`, `EMAIL`, `PHONE`, `TAXPAYER`) locally**, triggered `SEC_128A_AMNESTY`, `SEC_16_5_RETROSPECTIVE`, and `SEC_73_LIMITATION_CHECK`, and drafted a reply with **6 verified claims (`score=1.0`, `grounded_ratio=0.857`)**.
- **True Kernel-Enforced Multi-Tenancy:** Proved PostgreSQL Row-Level Security (`gst_app_user` `NOBYPASSRLS`) isolates Firm A's private records from Firm B while sharing all `77` public GST document records.

### B. Real-World Engineering Problems Encountered & Solved During Build
1. **Multi-Act Compilation Parsing (`518`-page NACIN PDF):**
   - *Problem:* Official GST compilations interleave `CGST Act`, `CGST Rules`, `IGST Act`, `IGST Rules`, `Schedules`, and frontmatter `INDEX` pages inside a single PDF. Naive chunking corrupted section/rule identities.
   - *Solution:* Built a state-machine legal parser ([legal_chunker.py](file:///F:/projects/gst-copilot/src/gst_copilot/ingestion/legal_chunker.py)) that skips frontmatter index pages, strips running headers, switches `doc_type` dynamically (`cgst_act`, `cgst_rule`, `igst_act`, `igst_rule`), splits oversized sections on `Provided that` / `Explanation` / sub-section boundaries, and preserves normalized `[nx0, ny0, nx1, ny1]` bounding boxes.
2. **Wrapped Inline Citations Creating False Sections (Page 77 Bug):**
   - *Problem:* Case-insensitive regex initially matched lowercase wrapped sentence text (`"section 16.]"`) inside Rule 37 as a new Section 16 header.
   - *Solution:* Tightened heading detection (case-sensitive `Section` / `Rule` prefix + alphabetic title validation), cutting noisy fragments from `978` to `965`, then separated footnotes from operative text to produce **`843` main clauses (+15 pack clauses)** with `217` footnoted chunks.
3. **Pascal GPU (`GTX 1050 Ti sm_61`) ONNX Runtime Compatibility:**
   - *Problem:* `onnxruntime-gpu 1.32` required CUDA 13 (which dropped Pascal `sm_61`), and `cuDNN 9.29` failed `cudnnReduceTensor` on `sm_61`.
   - *Solution:* Added live warmup + automatic fallback in [embedder.py](file:///F:/projects/gst-copilot/src/gst_copilot/ingestion/embedder.py) to multi-threaded INT8 ONNX (`CPUExecutionProvider`), achieving **~30–40 ms** per query embedding locally with zero GPU crashes and zero C: drive bloat.
4. **Cross-Encoder Latency vs. Accuracy Paradox (Solved with Data):**
   - *Problem:* Always running the cross-encoder reranker added ~500–1400 ms latency and slightly *lowered* MRR on citation-explicit queries (`0.983` vs `1.000`).
   - *Solution:* Measured 4-way ablations across **30 cited** and **20 conceptual** queries and built **Adaptive Routing (`mode="adaptive"`)**: cited queries route through `hybrid_rrf` (**82.62 ms p50, 1.000 MRR@6**), while conceptual queries invoke cross-encoder reranking (**1.000 Recall@6, 0.864 MRR@6**, `+0.192` MRR over dense-only).
5. **SQLAlchemy Unit-of-Work Foreign Key Ordering:**
   - *Problem:* Bulk inserting `LegalDocument` stubs and `AmendmentEdge` rows in one loop triggered a PostgreSQL `ForeignKeyViolationError`.
   - *Solution:* Added `await session.flush()` between parent `LegalDocument` stub creation and child `AmendmentEdge` inserts, cleanly backfilling **327 footnote-derived edges** (`342` total amendment edges including the 15 bitemporal pack updates).
6. **Zero `GEMINI_API_KEY`, Indian Data Residency & \$300 Credit Guardrail:**
   - *Solution:* Configured [client.py](file:///F:/projects/gst-copilot/src/gst_copilot/llm/client.py) to authenticate solely via a GCP project service account JSON (`google-auth` OAuth2 Bearer tokens) directly to **Vertex AI `asia-south1` (Mumbai)** (`gemini-2.5-flash`) with zero OpenAI/GPT dependencies, and enforced `MAX_LLM_CALLS_PER_DAY=100` in `.env` (atomically tracked in Redis `gst:llm_calls:{YYYY-MM-DD}` and exposed via `GET /metrics` `budget`) with automatic `extractive_budget_guard` fallback to protect the \$300 GCP free-credit budget.

---

## 5. How the Product Works End-to-End (User Flow)

1. User asks a GST question at **http://127.0.0.1:8002/** (e.g., *"Rule 86B restrictions"* or *"Can a company claim ITC on motor vehicles for employees?"*).
2. **Deterministic Router (<0.1 ms):** Extracts explicit `Section`/`Rule` citations and `FY` / `DD-MM-YYYY` dates.
3. **Two-Tier Redis Cache:**
   - **Tier 1 (Exact SHA-256):** ~1–3 ms hit.
   - **Tier 2 (Scoped Semantic NumPy Cache):** Embeds query (~30 ms), checks cosine `>= 0.96` inside the *exact same* `(target_date_int, citation_keys, top_k)` bucket (~1–2 ms) -> **~42 ms total**.
4. **Adaptive Retrieval + Amendment Graph:**
   - Cited query $\rightarrow$ Qdrant Hybrid RRF (`dense` + `BM25`) + temporal filter (`~56–83 ms`).
   - Conceptual query $\rightarrow$ Qdrant Hybrid RRF + local ONNX cross-encoder reranker (`~1.4s`).
   - PostgreSQL `AmendmentEdge` lookup attaches linked CBIC Notifications (`~6 ms`).
5. **SSE Streaming (`POST /ask/stream`):**
   - `event: sources` immediately sends retrieved clauses and jumps the `pdf.js` viewer to the right page with yellow bounding-box overlays.
   - `event: answer` invokes Vertex AI Gemini (`asia-south1`) with strict JSON schema decoding (`temperature=0.0`), runs the deterministic Python quote verifier, and streams back only verified claims.

---

## 6. Pitching Guide: Moat, Monetization & Roadmap

### Why Startups Fail Here vs. Why This Wins
- **Weak startups:** Wrap ChatGPT/OpenAI with flat PDF chunking, suffer hallucinations, leak client data to US servers, and have no version history.
- **Our moat:**
  1. **Temporal & Amendment Graph Data Model:** Point-in-time law (`effective_from`/`effective_to`) + notification edge lineage.
  2. **Deterministic Verification + PDF Box Grounding:** Auditable trust at clause granularity.
  3. **Low Unit Economics:** Embeddings, BM25, OCR/PDF parsing, reranking, and semantic caching all run on cheap compute / local ONNX; only final verified synthesis hits Vertex AI (`gemini-2.5-flash`), and Redis exact + semantic caching eliminates repeat LLM calls.

### Go-To-Market & Delivery Status
- **Phase 1 (Complete):** Core CGST/IGST Acts & Rules (`843` main clauses + `15` pack clauses, `342` amendment edges), Vertex AI `asia-south1` integration, SSE + `pdf.js` bounding-box UI, OTel `/metrics`, 50 golden/conceptual eval queries + adaptive routing.
- **Phase 2 (Complete):** Post–May 2024 CBIC & Finance Act (2024–2026) bitemporal updates (`Sec 74A`, `Sec 128A`, `Rule 164`, `Rule 47A`, `Sec 16(5)`, `Sec 20 ISD`, `Sec 38 IMS`, `Rule 67B`) + `as_of_date` FY UI toggle + `10/10` bitemporal eval (`p50=61.99 ms`).
- **Phase 3 (Complete):** **Show Cause Notice (`DRC-01` / `ASMT-10`) Analyzer (`POST /scn/analyze`)** with local DPDP PII redaction, statutory limitation/amnesty checks, citation-locked draft reply, and **1-click Microsoft Word `.docx` reply export (`POST /scn/export-docx`)**.
- **Phase 4 (Complete):** Multi-tenant HS256 JWT auth, PostgreSQL kernel RLS (`gst_app_user`), Qdrant `tenant_id` filtering, Redis tenant cache isolation, **Firm Vault (RLS) private PDF upload UI (`POST /documents/upload`)**, and containerized `Dockerfile` + Compose `full` profile. Future add-on: Microsoft Word (`Office.js`) redlining sidebar.
- **Option 2 (Complete):** `pdfplumber`-backed GST Rate & RCM Notification pack (`SAC 998314`, `SAC 9954`, `SAC 9963`, `GTA/Legal/Residential RCM` under `11/2017-CTR`, `13/2017-CTR`, `05/2022-CTR`), daily GCP credit guardrail (`MAX_LLM_CALLS_PER_DAY=100`), and **16-query End-to-End Vertex AI Eval (`12/12` in-scope grounded at `0.948` claim ratio; `4/4` out-of-scope refusal rate `1.0`)**.
- **CBIC Watcher & HITL Loop (Complete):** Automated GST Council / CBIC portal + watch-folder SHA-256 PDF diff watcher (`POST /sync/cbic/run`, `GET /sync/cbic`) with `0` LLM cost, plus per-claim **"Flag Citation / Flag Law"** HITL reporting and review queue (`POST/GET/PATCH /feedback/citation`) enforced by PostgreSQL tenant RLS.
- **Contract Auditor & Microsoft Word (`Office.js`) Add-in (Complete):** 6-rule Indian B2B GST & commercial contract auditor (`.docx`/`.pdf`/text + DPDP PII redaction, `Section 16(2)(aa)` ITC indemnity, `RCM`, `HSN/SAC`, `Rule 48(4)` IRN, `Section 20 ISD`, arbitration seat/stamp duty) at `POST /contracts/audit`, plus sideloadable MS Word `Office.js` sidebar (`GET /word-addin/taskpane.html`, `GET /word-addin/manifest.xml`) with 1-click fallback clause insertion.
- **Full Container Packaging & Demo Kit (Complete):** End-to-end `docker compose --profile full` stack (`postgres`, `qdrant`, `redis`, `api`) verified healthy on Linux containers (including cross-OS PDF path resolution, auto-Alembic startup, and `AUTH_REQUIRED=true` `401` enforcement), paired with [DEMO_AND_PITCH_SCRIPT.md](file:///F:/projects/gst-copilot/docs/DEMO_AND_PITCH_SCRIPT.md).
