# GST Compliance Copilot — 3-Minute Live Demo & Interview Pitch Script

> Use this script verbatim for **Startup / CA Firm Pitches** and **Google / Microsoft System Design Walkthroughs**. Every endpoint, UI tab, latency number, and guardrail below runs live on `http://127.0.0.1:8002/`.

---

## 0. Pre-Demo Checklist (30 Seconds Before Calling / Screen-Share)
1. Confirm services are running (`http://127.0.0.1:8002/health` $\rightarrow$ `{"status":"ok","postgres":true,"qdrant":true,"redis":true}`).
2. Open two browser tabs:
   - Tab 1: **http://127.0.0.1:8002/** (Main Copilot UI)
   - Tab 2: **http://127.0.0.1:8002/word-addin/taskpane.html** (Microsoft Word `Office.js` Sidebar)
3. Check `GET /metrics` (`Telemetry (/metrics)` button) to verify your `MAX_LLM_CALLS_PER_DAY=100` budget counter.

---

## 1. The 30-Second Hook (Why This Exists)
> *"Indian SMEs, CAs, and corporate legal teams face continuous GST changes across Finance Acts and CBIC Notifications. Generic AI chatbots fail in two fatal ways: they hallucinate section numbers, and they upload confidential client notices or contracts to US consumer endpoints, violating India's DPDP Act. We built a bitemporal, multi-tenant, citation-locked GST Compliance Copilot hosted on Indian residency (`asia-south1` Mumbai) with mathematical bounding-box verification and embedded Microsoft Word redlining."*

---

## 2. Live Demo Flow (2 Minutes 30 Seconds)

### Scene 1 — Bitemporal Research & PDF Bounding-Box Grounding (`0:00 – 0:50`)
1. On **Research Copilot**, keep **`Current Law (2026)`** and click the **`ISD Sec 20`** pill (or ask *"Is Input Service Distributor registration mandatory under Section 20?"*).
   - Point out: **clauses stream immediately (`event: sources`)** while Vertex AI `gemini-2.5-flash` (`asia-south1`) streams the citation-locked synthesis (`event: answer`).
   - Switch the date filter to **`FY 2023-24 (31-03-2024)`** and run the same query $\rightarrow$ point out it retrieves the **pre-2025 optional regime** (`effective_to=20250331`), whereas **`Current Law (2026)`** retrieves **mandatory ISD w.e.f. `01.04.2025`**.
2. Click any verified claim (`Verified (100%)`) $\rightarrow$ point to the **`pdf.js` yellow bounding-box highlight** jumping straight to the source statutory paragraph.
3. Click **`Flag Citation`** on any claim to show **Human-in-the-Loop (HITL)** continuous quality capture.

### Scene 2 — DRC-01 Notice Defense, Local DPDP Redaction & `.docx` Export (`0:50 – 1:35`)
1. Switch to **SCN / DRC-01 Analyzer** $\rightarrow$ click **`Load Sample DRC-01 (FY 2019-20)`** $\rightarrow$ click **`Analyze Notice & Draft Reply`**.
2. Highlight three engineering guarantees on screen:
   - **Zero PII Leaves India:** GSTIN, PAN, Phone, Email, DIN, and Taxpayer Name are masked locally (`[GSTIN_1]`, `[PAN_1]`) **before** Vertex AI is called.
   - **Deterministic Legal Rules:** Automatically detects `SEC_128A_AMNESTY` (`Rule 164` waiver), `SEC_16_5_RETROSPECTIVE`, and `SEC_74A` boundary checks.
   - **1-Click `.docx` Reply:** Click **`Download .docx Reply`** (`POST /scn/export-docx`) to generate a structured Word submission ready for portal upload.

### Scene 3 — B2B Contract GST Auditor + Microsoft Word Sidebar (`1:35 – 2:10`)
1. Switch to **Contract Auditor & Word** $\rightarrow$ click **`Sample Vendor MSA`** $\rightarrow$ leave `Vertex AI Memo` unchecked (`$0` LLM cost!) $\rightarrow$ click **`Audit Contract`**.
2. Show the **6-rule Indian risk breakdown** (`100/100` risk score: missing `Section 16(2)(aa)` GSTR-2B ITC indemnity, `"all-inclusive fee"` trap, missing `Rule 48(4)` IRN e-invoice, unallocated `RCM`, mandatory `Section 20 ISD`, and missing Indian Arbitration Seat / Stamp Duty) with **Word-ready fallback clauses**.
3. Switch briefly to Tab 2 (**`/word-addin/taskpane.html`**) and highlight that lawyers don't leave Microsoft Word — `Office.js` (`Word.run`) reads selected paragraphs and inserts fallback clauses directly inside `.docx` files (`Download manifest.xml`).

### Scene 4 — Enterprise Multi-Tenant RLS & CBIC Regulatory Moat (`2:10 – 2:30`)
1. Switch **Tenant** dropdown (`firm_sharma_ca` vs `firm_mehta_tax`) in **Firm Vault (RLS)** & **Regulatory Sync & HITL**:
   - Explain **kernel-enforced PostgreSQL Row-Level Security** via non-superuser role `gst_app_user` (`NOBYPASSRLS`) + Qdrant `MatchAny(["public", tenant_id])` filtering + HS256 JWTs.
   - Click **`Telemetry (/metrics)`** to highlight adaptive latency (**82.6 ms p50 cited / 42 ms semantic cache hit / 1.000 Recall@6 conceptual**), **`12/12` grounded in-scope** & **`4/4` out-of-scope refusal**, plus **`MAX_LLM_CALLS_PER_DAY=100`** billing guardrail.

---

## 3. High-Impact Closing Line (For Investors vs Hiring Managers)
* **For Angel / B2B Legal-Tech Pitches:** *"Our moat isn't a wrapper prompt—it's bitemporal Indian statutory graph engineering, kernel-level tenant isolation, and embedded MS Word / DRC-01 automation with near-zero marginal retrieval cost."*
* **For Google / Microsoft Engineering Interviews:** *"Every stage is empirically driven: we measured 4-way retrieval ablations (`n=50`) to invent citation-scoped semantic caching and adaptive routing, eliminated superuser RLS bypass traps with `NOBYPASSRLS`, and wrapped `gemini-2.5-flash` (`asia-south1`) in a deterministic quote verifier and hard Redis credit guardrail."*

---

## 4. Sideloading in Microsoft Word Desktop (Windows)
> Note: Chrome/Edge preview works standalone at **http://127.0.0.1:8002/word-addin/taskpane.html** on any PC. When running on a machine with Microsoft Word Desktop installed:
1. Create a folder (e.g., `F:\word_manifests\`) and share it on localhost via Windows Properties $\rightarrow$ Sharing $\rightarrow$ copy the UNC network path (`\\YOUR-PC\word_manifests`).
2. Save `gst-copilot-word-manifest.xml` (`GET /word-addin/manifest.xml`) into that shared folder.
3. In Microsoft Word Desktop: **File $\rightarrow$ Options $\rightarrow$ Trust Center $\rightarrow$ Trust Center Settings $\rightarrow$ Trusted Add-in Catalogs** $\rightarrow$ paste the UNC share URL $\rightarrow$ **Add catalog** $\rightarrow$ check **Show in Menu** $\rightarrow$ restart Word.
4. Click **Home $\rightarrow$ Add-ins $\rightarrow$ Shared Folder $\rightarrow$ GST Compliance Copilot** to dock the live sidebar directly inside Word!
