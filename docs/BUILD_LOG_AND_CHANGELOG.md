# GST Compliance Copilot — Complete Build Log, Decisions & Verification Journal

> Chronological record of every stage, architectural choice, real-world bug encountered, fix applied, and verified metric from Stage 1 through Step #4.

---

## Timeline Overview

| Milestone | Scope Delivered | Key Verification Outcome |
| :--- | :--- | :--- |
| **Stage 1** | Project scaffold on `F:`, Python 3.13 `.venv`, Docker Compose (`Postgres 16`, `Qdrant v1.10.0`, `Redis 7`), Alembic `0001`, PyMuPDF bbox chunker, ONNX hybrid embedder, FastAPI `/health`, `/search`, `/documents/{doc_id}/pdf` | `4 passed`, `ruff`/`mypy` green, `GET /health` `200 OK` |
| **PDF Ingest** | Inspected 518-page NACIN compilation (`CGST and IGST Act & Rules updated as on 01.05.2024.pdf`), upgraded chunker for multi-act transitions + wrapped-citation filter, tuned reranker & CPU INT8 fallback | `965` clean clauses indexed in Postgres & Qdrant |
| **Stage 2** | Vertex AI Gemini (`asia-south1`) Service Account JSON auth (no `GEMINI_API_KEY`, no GPT), deterministic quote verifier, SSE `/ask/stream`, side-by-side `pdf.js` bbox UI, CBIC footnote backfill, 15-query eval | `11 passed`, `333+` CBIC amendment edges, live Vertex `Rule 86B` `score=1.0` (`8` verified, `1` rejected), `Recall@6=1.0`, `MRR@6=1.0` |
| **Stage 3 + Step #1** | Scoped Redis semantic cache (`cosine >= 0.96`), OTel `/metrics`, 30-cited + 20-conceptual 4-way ablations, **Adaptive Routing** (`hybrid_rrf_cited` vs `hybrid_rerank_conceptual`), CI workflow, master docs | `16 passed`; Adaptive `p50=82.62 ms` (`MRR=1.0`) cited, `+0.192` MRR conceptual; semantic cache hit `42.14 ms` (`sim=0.9969`) |
| **Step #2** | Post–May 2024 CBIC & Finance Act (2024–2026) bitemporal updates (`Sec 74A`, `Sec 128A`, `Rule 164`, `Rule 47A`, `Sec 16(5)`, `Rule 142(2B)`, `Sec 20 ISD`, `Sec 38 IMS`, `Rule 67B`), `as_of_date` UI toggle | `19 passed`; `gst_bitemporal_2024_2026.jsonl` `Recall@6=1.0`, `MRR@6=1.0`, `p50=61.99 ms`; live `Sec 20` FY23-24 vs 2026 diff verified |
| **Step #3** | Local DPDP PII redactor, SCN (`DRC-01` / `ASMT-10`) deterministic parser & statutory defense checks, `POST /scn/analyze` PDF upload, UI SCN Analyzer tab | `24 passed`; live synthetic DRC-01 PDF test redacted `5` PII entities and drafted reply with `6` verified claims (`score=1.0`) |
| **Step #4** | HS256 JWT auth (`/auth/token`), `tenant_id` columns + Alembic `0002` & `0003` (`gst_app_user NOBYPASSRLS`), Qdrant `MatchAny` + Redis tenant bucketing, `Dockerfile` + Compose `full` profile | `28 passed`; live Postgres RLS proven (`firm_a` sees `1`, `firm_b` sees `0`, both see `77` public docs) |
| **Option 1** | Formatted `.docx` SCN reply export (`POST /scn/export-docx`), private tenant PDF upload (`POST /documents/upload`), `GET /documents` RLS listing, and **Firm Vault (RLS)** UI tab | `31 passed`; live `.docx` (`37,490` bytes) + end-to-end `firm_sharma_ca` vs `firm_mehta_tax` Postgres RLS & Qdrant search isolation verified |
| **Option 2** | Credit guardrail (`MAX_LLM_CALLS_PER_DAY=100` in `asia-south1`, `/metrics` `budget`), `pdfplumber` GST Rate & RCM pack (`6` core notifications), and 16-query Vertex AI E2E grounding + out-of-scope refusal eval | `34 passed` (`ruff`, `mypy`, `pytest`); `6/6` rate/RCM chunks indexed; E2E `12/12` grounded (`0.948` claim ratio), `4/4` OOS refusals |

---

## Detailed Engineering Log & Incidents Solved

### 1. Storage & `C:` Drive Isolation
* **Goal:** Prevent `.venv`, HuggingFace/FastEmbed weights, Docker volumes, and temp files from consuming `C:`.
* **Action:** Pinned `UV_CACHE_DIR=F:\.uv-cache`, `FASTEMBED_CACHE_PATH=F:\projects\gst-copilot\.cache\fastembed`, `HF_HOME=F:\.hf-cache`, `TORCH_HOME=F:\projects\gst-copilot\.cache\torch`, and `TMP`/`TEMP` inside [activate_env.ps1](file:///F:/projects/gst-copilot/activate_env.ps1), [.vscode/settings.json](file:///F:/projects/gst-copilot/.vscode/settings.json), and [config.py](file:///F:/projects/gst-copilot/src/gst_copilot/config.py). Bind-mounted Postgres, Qdrant, and Redis volumes under `F:\projects\gst-copilot\data\`.
* **Port Isolation:** Checked `docker ps` and found `finrag` (`5432`, `6333`, `6379`) and `astroai` (`5433`, `6380`, `8000`) active on the machine. Assigned `gst-copilot` dedicated ports: Postgres `5434`, Qdrant `6335`/`6336`, Redis `6381`, FastAPI `8002`.

### 2. GTX 1050 Ti (Pascal `sm_61`) ONNX / CUDA Investigation
* **Issue 1:** Initial `onnxruntime-gpu==1.32.0` + CUDA 13 failed with `CUBLAS failure 8: the function requires an architectural feature absent from the device` (CUDA 13 dropped Pascal `sm_61`).
* **Issue 2:** Downgrading to `onnxruntime-gpu==1.26.0` (CUDA 12.9 + cuDNN 9.29) failed on first inference with `CUDNN_STATUS_EXECUTION_FAILED_CUDART` inside `cudnnReduceTensor` (`MaskReduceSum_0`).
* **Fix:** Replaced dead GPU dependencies with lean `fastembed` + `onnxruntime` CPU INT8 using `threads=os.cpu_count()` plus a warmup-and-fallback guard in [embedder.py](file:///F:/projects/gst-copilot/src/gst_copilot/ingestion/embedder.py). Query embeddings execute in **~30–45 ms**.
* **Reranker Optimization:** Replaced `BAAI/bge-reranker-base` (1.11 GB fp32, `2.4–3.3s` CPU latency) with `Xenova/ms-marco-MiniLM-L-6-v2` (~90 MB, `~220–940 ms` on 15 candidates).

### 3. Real PDF Parsing Edge Cases (`518`-Page NACIN PDF)
* **Issue 1:** The PDF combined `CGST Act`, `CGST Rules`, `IGST Act`, `IGST Rules`, and `Schedules` in topic order, plus 6 frontmatter `INDEX` pages and running headers (`CGST Act and Rules and IGST Act and Rules`).
* **Fix:** Built state transitions (`IGST Act, 2017`, `IGST RULES`, `ACT`, `RULES`, `SCHEDULE`) and index skipping in [legal_chunker.py](file:///F:/projects/gst-copilot/src/gst_copilot/ingestion/legal_chunker.py).
* **Issue 2:** Live query `Q2_16_2_aa` surfaced a false chunk on page 77 (`Section 16: ]`) caused by case-insensitive regex matching wrapped lowercase `"section 16.]"` inside Rule 37.
* **Fix:** Made `EXPLICIT_SECTION_RE` and `EXPLICIT_RULE_RE` case-sensitive, rejected punctuation-only titles, added a regression test, and cleanly re-ingested via `pipeline.py --replace` (`978` noisy chunks $\rightarrow$ **`965` clean chunks**).

### 4. Vertex AI Service Account JSON Auth (No API Key / No GPT)
* **Requirement:** Authenticate strictly with a GCP project service account JSON file (zero `GEMINI_API_KEY` in `.env`, zero OpenAI/GPT).
* **Implementation:** [client.py](file:///F:/projects/gst-copilot/src/gst_copilot/llm/client.py) loads `credentials/gcp-service-account.json` via `google-auth`, auto-reads `project_id`, caches/refreshes OAuth2 Bearer tokens, and calls `asia-south1-aiplatform.googleapis.com` (`gemini-2.5-flash`).
* **Live Proof:** Verified `Rule 86B` (`8` claims `score=1.0`, `1` ungrounded claim automatically rejected, `grounded_ratio=0.889`) and `POST /scn/analyze` (`6` claims `score=1.0`, `1` rejected, `grounded_ratio=0.857`).

### 5. Empirical Ablation Driving Adaptive Routing
* **Observation:**
  * On `gst_golden_30.jsonl` (cited queries), `hybrid_rrf` achieved `Recall@6=1.0`, **`MRR@6=1.0`**, `p50=141.22 ms` (`82.62 ms` under `adaptive`), whereas always running MS-MARCO reranking dropped MRR to `0.983` and raised `p50` to `634.58 ms`.
  * On `gst_conceptual_20.jsonl` (no section numbers), cross-encoder reranking boosted `MRR@6` from `0.672` (`dense_only`) and `0.771` (`hybrid_rrf`) to **`0.864`** (`+0.192` MRR, `Recall@6=1.0`).
* **Decision:** Implemented `mode="adaptive"` in [search.py](file:///F:/projects/gst-copilot/src/gst_copilot/retrieval/search.py) to use `hybrid_rrf_cited` when `citation_keys` are detected and `hybrid_rerank_conceptual` when queries are open-ended.

### 6. Bitemporal 2024–2026 Amendments & SQLAlchemy Flush Fix
* **Bug Fixed:** Initial CBIC footnote backfill hit `ForeignKeyViolationError` because SQLAlchemy flushed child `amendment_edges` before parent `legal_documents` stubs. Added `await session.flush()` in [amendment_extractor.py](file:///F:/projects/gst-copilot/src/gst_copilot/ingestion/amendment_extractor.py).
* **SSL Fix:** Indian government NIC/CBIC sites failed default `certifi` SSL verification; injected OS trust store via `truststore.inject_into_ssl()` in [cbic_sync.py](file:///F:/projects/gst-copilot/src/gst_copilot/ingestion/cbic_sync.py).
* **Post–May 2024 Pack:** Applied 9 verified 2024–2026 updates (`Section 16(5)`, `Section 74A`, `Section 128A`, `Rule 164`, `Rule 47A`, `Rule 142(2B)`, `Section 20` mandatory ISD, `Section 38` IMS, `Rule 67B`). Verified `CGST_SEC_20` returns pre-2025 text for `as_of_date="2024-03-31"` and post-April 2025 mandatory ISD text for Current Law.

### 7. PostgreSQL Superuser RLS Trap Caught & Fixed
* **Bug Caught:** Inspecting `pg_roles` showed `gst_admin` had `rolsuper=True, rolbypassrls=True`, meaning Postgres superusers silently bypass `FORCE ROW LEVEL SECURITY`!
* **Fix:** Added migration [0003_rls_app_role.py](file:///F:/projects/gst-copilot/alembic/versions/0003_rls_app_role.py) creating `gst_app_user` (`NOSUPERUSER NOBYPASSRLS`) and updated `set_session_tenant()` in [session.py](file:///F:/projects/gst-copilot/src/gst_copilot/db/session.py) to run `SET LOCAL ROLE gst_app_user` inside every `tenant_session()`.
* **Live Proof:** `firm_a` inserted a private memo and saw `1` private + `77` public docs; `firm_b` saw **`0` private docs of `firm_a`** and `77` public docs.

### 8. Option 1: CA Workflow Completion (`.docx` Export & Tenant Vault)
* **Formatted `.docx` Export ([docx_exporter.py](file:///F:/projects/gst-copilot/src/gst_copilot/notices/docx_exporter.py)):** Installed `python-docx==1.2.0` into `.venv` on `F:` and built `build_scn_reply_docx()`, generating structured Word replies containing notice metadata, preliminary statutory checks, legal submissions, a 4-column verified statutory authorities table, prayer, and DPDP placeholder disclaimer (`POST /scn/export-docx`).
* **Tenant PDF Upload & Vault UI ([main.py](file:///F:/projects/gst-copilot/src/gst_copilot/api/main.py), [index.html](file:///F:/projects/gst-copilot/src/gst_copilot/ui/index.html)):** Added `POST /documents/upload` (saving raw PDFs under `data/raw_pdfs/tenants/{tenant_id}/`, indexing with `tenant_id` in Postgres + Qdrant, and invalidating Redis caches) and `GET /documents` under PostgreSQL RLS.
* **Live Verification:** `firm_sharma_ca` uploaded a private PDF (`1` chunk) and retrieved it in both `GET /documents` and `POST /search`, while `firm_mehta_tax` received **`False` / zero access** across both Postgres RLS and Qdrant search (`POST /scn/export-docx` returned `37,490` bytes). All `31/31` unit tests passed.

### 9. Option 2: Credit Guardrail, GST Rate & RCM Pack, and E2E Grounding Eval
* **Model & \$300 GCP Credit Protection ([config.py](file:///F:/projects/gst-copilot/src/gst_copilot/config.py), [client.py](file:///F:/projects/gst-copilot/src/gst_copilot/llm/client.py), [main.py](file:///F:/projects/gst-copilot/src/gst_copilot/api/main.py)):** Kept `gemini-2.5-flash` pinned in `asia-south1` (Mumbai) for Indian data residency and added `MAX_LLM_CALLS_PER_DAY=100` in `.env` / `.env.example`. `GeminiSynthesisClient` now tracks daily calls atomically in Redis (`gst:llm_calls:{YYYY-MM-DD}`, 48h TTL, with in-memory fallback) via `_try_consume_daily_budget()`, degrades gracefully to `extractive_budget_guard` when capped, and exposes live counters on `GET /metrics` (`budget`).
* **GST Rate & RCM Notification Pack ([gst_rates_pack.py](file:///F:/projects/gst-copilot/src/gst_copilot/ingestion/gst_rates_pack.py)):** Added `pdfplumber` multi-column table parsing (`extract_rate_rows_from_pdf`) plus `CORE_RATE_AND_RCM_SPECS` / `apply_core_rate_pack()` indexing 6 high-demand SAC & RCM provisions into Postgres + Qdrant: `GST_SAC_998314` (`11/2017-CTR`), `GST_SAC_9954`, `GST_SAC_9963`, `GST_RCM_GTA` (`13/2017-CTR`), `GST_RCM_LEGAL`, and `GST_RCM_RESIDENTIAL` (`05/2022-CTR`).
* **End-to-End Vertex AI Grounding & Out-of-Scope Eval ([e2e_runner.py](file:///F:/projects/gst-copilot/src/gst_copilot/evals/e2e_runner.py), [gst_e2e_grounding_16.jsonl](file:///F:/projects/gst-copilot/evals/gst_e2e_grounding_16.jsonl)):** Ran 16 live queries (`12` in-scope statutory/rate/RCM + `4` out-of-scope refusal traps) against `vertex:asia-south1/gemini-2.5-flash`:
  * **In-scope (`12/12`):** `in_scope_grounded_rate = 1.0`, `mean_grounded_ratio = 0.948`, retrieval `hit = True` on all `12/12`.
  * **Out-of-scope (`4/4`):** `out_of_scope_refusal_rate = 1.0` (`insufficient=True`, `claims=0`, `rejected=0` for Income Tax 80C, Companies Act DIN KYC, Customs Baggage Rules, and FEMA ODI).
  * **Latency & Quality Gates:** `p50_ms = 3962.07`, `ruff check src tests` clean, `mypy src` clean across `33` files, and `34/34` `pytest` tests passing (`tests/test_option2_budget_and_rates.py`).
