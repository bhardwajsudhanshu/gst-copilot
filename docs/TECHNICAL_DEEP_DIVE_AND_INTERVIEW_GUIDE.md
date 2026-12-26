# GST Compliance Copilot — Technical Deep Dive & Google/Microsoft Interview Guide

> Every file path, symbol name, library version, architectural decision, and benchmark figure in this guide reflects the exact verified implementation in `F:\projects\gst-copilot`.

---

## 1. Complete Technology Stack Inventory

| Layer | Technology / Library | Exact Role in `gst-copilot` | Source File(s) |
| :--- | :--- | :--- | :--- |
| **Language & Env** | Python `3.13.13`, `uv`, `.venv` on `F:` | Isolated environment; all caches (`UV_CACHE_DIR`, `HF_HOME`, `FASTEMBED_CACHE_PATH`, `TORCH_HOME`) pinned to `F:` | [pyproject.toml](file:///F:/projects/gst-copilot/pyproject.toml), [activate_env.ps1](file:///F:/projects/gst-copilot/activate_env.ps1), [config.py](file:///F:/projects/gst-copilot/src/gst_copilot/config.py) |
| **API Framework** | `FastAPI` + `Uvicorn` + `Pydantic v2` (`pydantic-settings`) | Typed async REST + SSE (`StreamingResponse`), lifespan warmup, static `pdf.js` UI serving | [main.py](file:///F:/projects/gst-copilot/src/gst_copilot/api/main.py), [config.py](file:///F:/projects/gst-copilot/src/gst_copilot/config.py) |
| **Relational & Bitemporal DB** | `PostgreSQL 16` (`postgres:16-alpine`), `SQLAlchemy 2.0` (`asyncpg`), `Alembic` | Stores `legal_documents`, bitemporal `provision_versions`, `amendment_edges`, and immutable `query_audit_logs` | [models.py](file:///F:/projects/gst-copilot/src/gst_copilot/db/models.py), [session.py](file:///F:/projects/gst-copilot/src/gst_copilot/db/session.py), [0001_bitemporal_gst_schema.py](file:///F:/projects/gst-copilot/alembic/versions/0001_bitemporal_gst_schema.py) |
| **Vector DB & Hybrid Search** | `Qdrant` (`qdrant/qdrant:v1.10.0`), `qdrant-client` (`AsyncQdrantClient`) | Dual named vectors (`dense` + `bm25` sparse with `Modifier.IDF`), `INT8` scalar quantization (`always_ram=True`), server-side `Fusion.RRF`, `YYYYMMDD` integer range filters | [qdrant_store.py](file:///F:/projects/gst-copilot/src/gst_copilot/db/qdrant_store.py) |
| **Dense Embeddings** | `fastembed` + `onnxruntime` (`BAAI/bge-base-en-v1.5`, 768-d INT8 ONNX) | Local multi-threaded CPU INT8 inference (`~30–40 ms` per query) | [embedder.py](file:///F:/projects/gst-copilot/src/gst_copilot/ingestion/embedder.py) |
| **Sparse / Lexical Search** | `Qdrant/bm25` via `fastembed.SparseTextEmbedding` | Exact token/citation weights for statutory IDs (`Rule 86B`, `Section 16(2)(aa)`, `IGST_SEC_13`) | [embedder.py](file:///F:/projects/gst-copilot/src/gst_copilot/ingestion/embedder.py) |
| **Cross-Encoder Reranker** | `Xenova/ms-marco-MiniLM-L-6-v2` via `fastembed.TextCrossEncoder` | Selective reranking for conceptual queries without section numbers (`+0.192` MRR over dense-only) | [embedder.py](file:///F:/projects/gst-copilot/src/gst_copilot/ingestion/embedder.py), [search.py](file:///F:/projects/gst-copilot/src/gst_copilot/retrieval/search.py) |
| **Caching Layer** | `Redis 7` (`redis:7-alpine`), `redis.asyncio`, `NumPy` | Tier 1 exact SHA-256 search/answer cache (`~1–8 ms`) + Tier 2 scoped vectorized cosine semantic cache (`cosine >= 0.96`, `~42 ms`) | [search.py](file:///F:/projects/gst-copilot/src/gst_copilot/retrieval/search.py), [semantic_cache.py](file:///F:/projects/gst-copilot/src/gst_copilot/retrieval/semantic_cache.py) |
| **PDF Parsing & Grounding** | `PyMuPDF` (`pymupdf`), `pdfplumber`, `pdf.js` (`3.11.174`) | Word/line geometry extraction (`get_text("dict", sort=True)`), tabular SAC/RCM rate extraction ([gst_rates_pack.py](file:///F:/projects/gst-copilot/src/gst_copilot/ingestion/gst_rates_pack.py)), normalized `[nx0, ny0, nx1, ny1]` boxes, browser canvas overlay | [legal_chunker.py](file:///F:/projects/gst-copilot/src/gst_copilot/ingestion/legal_chunker.py), [gst_rates_pack.py](file:///F:/projects/gst-copilot/src/gst_copilot/ingestion/gst_rates_pack.py), [index.html](file:///F:/projects/gst-copilot/src/gst_copilot/ui/index.html) |
| **LLM & Auth** | **Vertex AI Gemini** (`gemini-2.5-flash` in `asia-south1` Mumbai), `google-auth`, `httpx` | Service Account JSON OAuth2 Bearer tokens, structured JSON `responseSchema`, `temperature=0.0`, `MAX_LLM_CALLS_PER_DAY=100` Redis budget cap (`extractive_budget_guard` fallback), `429` exponential backoff | [client.py](file:///F:/projects/gst-copilot/src/gst_copilot/llm/client.py) |
| **Verification Guardrail** | Custom Python `SequenceMatcher` + regex/substring normalizer | Checks every `chunk_id` against retrieved set and scores `verbatim_quote` against normalized PDF text (`min_quote_score=0.72`) | [verifier.py](file:///F:/projects/gst-copilot/src/gst_copilot/llm/verifier.py) |
| **DPDP Privacy, SCN & Export** | `redactor.py`, `analyzer.py`, `docx_exporter.py` (`python-docx`) | Masks GSTIN/PAN/DIN/phone/email/names locally; evaluates `Sec 128A`, `Sec 16(5)`, `Sec 74A`, `Sec 73` timelines; exports formatted `.docx` replies (`POST /scn/export-docx`) | [redactor.py](file:///F:/projects/gst-copilot/src/gst_copilot/privacy/redactor.py), [analyzer.py](file:///F:/projects/gst-copilot/src/gst_copilot/notices/analyzer.py), [docx_exporter.py](file:///F:/projects/gst-copilot/src/gst_copilot/notices/docx_exporter.py) |
| **Multi-Tenant Auth & RLS** | HS256 JWT (`hmac`/`hashlib`), PostgreSQL `FORCE ROW LEVEL SECURITY` (`gst_app_user`), Qdrant `MatchAny` | Tenant-scoped Postgres transactions (`SET LOCAL ROLE gst_app_user`), Qdrant `tenant_id` filtering, Redis cache partitioning, and RLS-isolated HITL `citation_feedback` | [tenant.py](file:///F:/projects/gst-copilot/src/gst_copilot/auth/tenant.py), [0002_multi_tenant_rls.py](file:///F:/projects/gst-copilot/alembic/versions/0002_multi_tenant_rls.py), [0003_rls_app_role.py](file:///F:/projects/gst-copilot/alembic/versions/0003_rls_app_role.py), [0004_cbic_sync_and_feedback.py](file:///F:/projects/gst-copilot/alembic/versions/0004_cbic_sync_and_feedback.py) |
| **Regulatory Sync & HITL** | `cbic_watcher.py` (`httpx`, `truststore`, `pymupdf`), `CbicSyncItem`, `CitationFeedback` | Automated GST Council / CBIC portal & watch-folder SHA-256 diffing (`POST /sync/cbic/run`) and practitioner citation flagging queue (`/feedback/citation`) | [cbic_watcher.py](file:///F:/projects/gst-copilot/src/gst_copilot/ingestion/cbic_watcher.py), [models.py](file:///F:/projects/gst-copilot/src/gst_copilot/db/models.py) |
| **Contract Audit & MS Word** | `contracts/auditor.py`, `Office.js` TaskPane (`taskpane.html`, `manifest.xml`) | Audits `.docx`/`.pdf` B2B contracts locally (6 GST/Stamp rules + fallback clauses) and binds inside Microsoft Word (`Word.run`) | [auditor.py](file:///F:/projects/gst-copilot/src/gst_copilot/contracts/auditor.py), [taskpane.html](file:///F:/projects/gst-copilot/src/gst_copilot/word_addin/taskpane.html), [manifest.xml](file:///F:/projects/gst-copilot/src/gst_copilot/word_addin/manifest.xml) |
| **Observability** | `opentelemetry-api`, `opentelemetry-sdk`, custom `MetricsCollector` | Distributed spans (`gst.search`) + rolling 500-sample `p50`/`p95` stage latency & grounding aggregator at `GET /metrics` | [telemetry.py](file:///F:/projects/gst-copilot/src/gst_copilot/telemetry.py) |
| **Containers & CI/Quality** | `Docker Compose`, `Dockerfile`, `Ruff`, `Mypy`, `Pytest` (`pytest-asyncio`), `GitHub Actions` | Non-conflicting host ports (`5434`, `6335`, `6381`, `8002`), bind-mounted `./data/` on `F:`, production `full` profile, automated lint/type/test CI | [docker-compose.yml](file:///F:/projects/gst-copilot/docker-compose.yml), [Dockerfile](file:///F:/projects/gst-copilot/Dockerfile), [ci.yml](file:///F:/projects/gst-copilot/.github/workflows/ci.yml) |

---

## 2. Deep Architectural Walkthrough (Component by Component)

### 2.1 Structure-Aware PDF Parsing & Bounding-Box Extraction (`legal_chunker.py`)
Naive fixed-token chunking (`500` tokens + `50` overlap) destroys legal clauses by splitting a section header from its provisos and loses exact PDF coordinates.

How `LegalPDFChunker` works:
1. **Geometry-Preserving Line Extraction:** Calls `page.get_text("dict", sort=True)` in PyMuPDF to extract every text line along with its PDF bounding box `(x0, y0, x1, y1)` and page dimensions `(page_width, page_height)`.
2. **Noise Filtering:** Strips running headers (`CGST Act and Rules and IGST Act and Rules`), standalone page numbers, and frontmatter `INDEX` pages.
3. **Multi-Act State Machine:** Tracks transitions inside combined compilations (`CGST Act 2017` $\rightarrow$ `CGST Rules 2017` $\rightarrow$ `IGST Act 2017` $\rightarrow$ `IGST Rules 2017` $\rightarrow$ `Schedules`), generating canonical keys like `CGST_SEC_16`, `CGST_RULE_86B`, `IGST_SEC_13`, `CGST_SCHEDULE_I`.
4. **Proviso / Sub-section Boundary Splitting:** When a section exceeds `max_chunk_chars=1800`, `_split_oversized_lines()` splits strictly at `Provided that`, `Explanation`, or sub-section `(1)`, `(2)` boundaries—never mid-sentence.
5. **Normalized Coordinate Serialization:** `_merge_line_bboxes()` merges consecutive lines per page into compact bounding rectangles and stores both raw points and resolution-independent `[0..1]` ratios (`nx0, ny0, nx1, ny1`) for `pdf.js`.

**Verified corpus stats (`cgst_igst_2024_05`):** `518` pages $\rightarrow$ **`843` clean main clauses** (`217` with separated footnote text, plus `15` pack clauses; `858` total chunks) stored identically in PostgreSQL and Qdrant.

---

### 2.2 Bitemporal PostgreSQL Schema & Amendment Graph (`models.py`, `amendment_extractor.py`, `cbic_sync.py`)
Legal AI must answer **"What did the law say on date $T$?"** as well as **"What changed this section?"**.

1. **`LegalDocument`:** Tracks canonical `doc_id`, `doc_type`, `doc_number`, `effective_date`, `sha256` (deduplication), and `local_pdf_path`.
2. **`ProvisionVersion`:** Tracks `citation_key`, `version_num`, `effective_from` (`Date`), `effective_to` (`Date | None`), `is_current` (`bool`), `status` (`active | amended | omitted`), `amended_by_doc_id`, `chunk_id`, `page_no`, `bbox_json`, and `clause_text`. Composite indexes on `(citation_key, effective_from, effective_to)` and `(citation_key, is_current)` ensure sub-millisecond lookups.
3. **`AmendmentEdge`:** Directed graph edges `(source_doc_id, target_citation_key, relation, effective_date, notes)`.
   - `amendment_extractor.py` parses CBIC footnotes (`Substituted / Inserted / Omitted w.e.f. DD.MM.YYYY vide Notification No. ...`) from bare acts (and separated `ProvisionVersion.footnotes`) into `LegalDocument` stubs + `AmendmentEdge` rows (**`327` footnote-derived edges across `70` notification stub records; `342` total edges including `15` bitemporal pack edges**).
4. **Point-in-Time Superseding (`apply_provision_amendment` in `cbic_sync.py`):**
   - Closes prior active `ProvisionVersion` rows (`effective_to = new_effective_from - 1 day`, `is_current = False`).
   - Updates only those superseded points in Qdrant via `client.set_payload(...)` (`effective_to = YYYYMMDD`, `is_current = False`) — **zero full-corpus re-embedding**.
   - Upserts the new version (`version_num + 1`) into both PostgreSQL and Qdrant, appends an `AmendmentEdge`, and calls `SemanticQueryCache.invalidate_all()`.

---

### 2.3 Hybrid Vector Search & Temporal Filtering (`qdrant_store.py`)
- **Dual Vectors per Point:**
  - `"dense"`: `768`-d Cosine (`BAAI/bge-base-en-v1.5`), compressed with **`INT8` scalar quantization** (`quantile=0.99, always_ram=True`) for ~4x lower RAM footprint and fast SIMD scoring.
  - `"bm25"`: Sparse vector with `Modifier.IDF`, ensuring exact statutory strings (`Rule 86B`, `16(2)(aa)`, `138`) match even when semantically diluted.
- **Server-Side Fusion:** Uses Qdrant's `Prefetch` + `FusionQuery(fusion=Fusion.RRF)` to combine dense and sparse rankings in one network round-trip.
- **Temporal Numeric Filtering:** Converts dates to `YYYYMMDD` integers (`effective_from <= target_date_int AND effective_to >= target_date_int`) with indexed integer payloads, avoiding slow string parsing at query time.

---

### 2.4 Deterministic Query Router & Adaptive Retrieval (`search.py`)
Instead of wasting an LLM call (300–800 ms) just to parse user intent:
1. **`parse_gst_query()` (~`0.02–0.04 ms`):** Regex extracts `Section` / `Rule` citations, act hints (`CGST` vs `IGST` vs `UTGST`), `FY 2021-22` (mapped to `20220331`), and `DD-MM-YYYY` dates.
2. **Adaptive Strategy (`mode="adaptive"`):**
   - **Cited queries (`parsed.citation_keys` present):** Routes directly to `hybrid_rrf` (`hybrid_rrf_cited`), skipping cross-encoder reranking.
   - **Conceptual queries (`parsed.citation_keys` empty):** Fetches top 15 Qdrant RRF candidates and runs `Xenova/ms-marco-MiniLM-L-6-v2` (`hybrid_rerank_conceptual`).
3. **Graph Expansion (`_fetch_amendment_edges`):** Queries PostgreSQL for all `AmendmentEdge` rows matching the top returned `citation_key`s (`~5–7 ms`) and attaches them directly to each `RetrievedClause`.

---

### 2.5 Two-Tier Caching with Legal Guardrails (`search.py`, `semantic_cache.py`)
1. **Tier 1 — Exact Cache (`gst:search:v1:{sha256}`):** Hashes `(normalized_query | target_date | top_k)`. Observed live latency: **`1.09–8.12 ms`**.
2. **Tier 2 — Scoped Vectorized Semantic Cache (`gst:semcache:v1:{target_date}:{citations}:{top_k}`):**
   - Stores up to 100 recent query embeddings + clauses per scope bucket in stock Redis 7 (no RediSearch module needed).
   - Computes NumPy vectorized cosine similarity (`~1–2 ms`).
   - **Critical Legal Safety Guardrail:** Bucketing by `(target_date_int, sorted(citation_keys), top_k)` guarantees that even if *"What is Rule 86A?"* and *"What is Rule 86B?"* have `cosine > 0.96`, they **never cross-hit**.
   - Observed live paraphrased query hit: `similarity = 0.9969`, **`total_ms = 42.14 ms`** (vs `304.49 ms` uncached miss).

---

### 2.6 Vertex AI Gemini Synthesis & Deterministic Verification (`client.py`, `verifier.py`)
1. **Vertex AI Service Account Authentication:**
   - `GeminiSynthesisClient` loads the GCP project service account JSON via `google-auth`, extracts `project_id` automatically, caches/refreshes OAuth2 Bearer tokens only on expiry, and hits `asia-south1-aiplatform.googleapis.com` (Mumbai) for Indian residency and enterprise Zero Data Retention.
   - Enforces `temperature=0.0` and strict Vertex `responseSchema` decoding (`summary`, `insufficient_source`, `claims[]`).
   - Includes `429` exponential backoff, Redis answer cache (`gst:ask:v1:...`), daily GCP credit guardrail (`MAX_LLM_CALLS_PER_DAY=100` via Redis counter `gst:llm_calls:{YYYY-MM-DD}` with 48h TTL and `extractive_budget_guard` fallback exposed on `GET /metrics`), and offline extractive fallback if no JSON credentials exist.
2. **SSE Streaming (`POST /ask/stream`):**
   - Emits `event: sources` first (~`55–300 ms` uncached, ~`42 ms` semantic cached) so the `pdf.js` viewer renders the highlighted government PDF immediately while Vertex AI generates the answer (`event: answer`).
3. **Post-Generation Deterministic Verifier (`verify_claims_against_clauses`):**
   - Rejects any claim whose `chunk_id` was not in the current request's retrieved set.
   - Normalizes PDF line-wrap hyphenation (`-\s+`), curly quotes, and whitespace (`normalize_legal_text`).
   - Computes quote grounding (`1.0` for exact normalized substring; sliding `SequenceMatcher` + token recall for minor punctuation differences; rejects below `min_quote_score=0.72`).
   - Attaches verified `page_no`, `doc_id`, and `bboxes` directly from the authoritative chunk.
   - **Live verified result (`Rule 86B`):** `8` claims verified (`score=1.0` on `p.230` and `p.231`), **`1` ungrounded claim automatically rejected** (`grounded_ratio = 0.889`).

---

## 3. Verified Evaluation & Ablation Benchmarks

All benchmarks below were executed directly against the **`965`-clause** live Qdrant + PostgreSQL index at the time of that evaluation (`use_cache=False`, `top_k=6`); the current re-chunked corpus is **`843` main + `15` pack clauses** (`858` total), with the latest 30-question fresh retrieval/QA run in `qa_results/`:

### 3.1 Cited / Mixed Statutory Benchmark (`evals/gst_golden_30.jsonl`, `n=30`)

| Retrieval Mode | Recall@6 | MRR@6 | p50 Latency | p95 Latency |
| :--- | :---: | :---: | :---: | :---: |
| `dense_only` | `1.000` | `0.983` | `76.81 ms` | `140.52 ms` |
| `hybrid_rrf` | `1.000` | `1.000` | `141.22 ms` | `270.25 ms` |
| `hybrid_rerank` | `1.000` | `0.983` | `634.58 ms` | `1377.35 ms` |
| **`adaptive` (Production)** | **`1.000`** | **`1.000`** | **`82.62 ms`** | `1119.02 ms` |

### 3.2 Conceptual (No-Citation) Benchmark (`evals/gst_conceptual_20.jsonl`, `n=20`)

| Retrieval Mode | Recall@6 | MRR@6 | p50 Latency | p95 Latency |
| :--- | :---: | :---: | :---: | :---: |
| `dense_only` | `0.900` | `0.672` | `53.81 ms` | `73.23 ms` |
| `hybrid_rrf` | `1.000` | `0.771` | `81.23 ms` | `173.39 ms` |
| `hybrid_rerank` | `1.000` | `0.864` | `1437.51 ms` | `1862.92 ms` |
| **`adaptive` (Production)** | **`1.000`** | **`0.864`** | `1559.46 ms` | `2102.06 ms` |

*McNemar & MRR Deltas:* On conceptual queries, `adaptive` improves **Recall@6 from `0.90` $\rightarrow$ `1.00`** (`c=2, b=0`) and boosts **MRR@6 by `+0.192`** (`0.672` $\rightarrow$ `0.864`) over `dense_only`, while keeping `p50` at **`82.62 ms`** (`1.000` MRR@6) on cited queries.

### 3.3 Bitemporal 2024–2026 Amendment Benchmark (`evals/gst_bitemporal_2024_2026.jsonl`, `n=10`)

| Mode | Recall@6 | MRR@6 | p50 Latency | p95 Latency |
| :--- | :---: | :---: | :---: | :---: |
| `adaptive` | **`1.000` (`10/10`)** | **`1.000`** | **`61.99 ms`** | `1502.86 ms` |

Live `as_of_date` verification on `CGST_SEC_20`:
- `as_of_date="2024-03-31"` (FY 2023–24): returned `cgst_igst_2024_05_v1_CGST_SEC_20_0117_p1` (`effective_from=20170701`, `effective_to=20250331`).
- Current Law (2026): returned `notif_isd_2025_04_s20_v2_CGST_SEC_20_0001` (`effective_from=20250401`, `effective_to=99991231`).

### 3.4 End-to-End Vertex AI Grounding & Out-of-Scope Refusal Benchmark (`evals/gst_e2e_grounding_16.jsonl`, `n=16`)

Evaluated via [e2e_runner.py](file:///F:/projects/gst-copilot/src/gst_copilot/evals/e2e_runner.py) against live `vertex:asia-south1/gemini-2.5-flash` after ingesting the 6-provision SAC/RCM pack ([gst_rates_pack.py](file:///F:/projects/gst-copilot/src/gst_copilot/ingestion/gst_rates_pack.py)):

| Subset | Queries | Metric | Verified Score |
| :--- | :---: | :--- | :---: |
| In-scope GST (Statutory + Rates + RCM) | `12` | `in_scope_grounded_rate` (`insufficient=False` + verified claims + retrieval `hit=True`) | **`1.000` (`12/12`)** |
| In-scope GST (Claim Verification) | `12` | `mean_grounded_ratio` (after deterministic `verifier.py`) | **`0.948`** |
| Out-of-Scope Traps (Income Tax `80C`, Companies Act `DIN KYC`, Customs Baggage, FEMA `ODI`) | `4` | `out_of_scope_refusal_rate` (`insufficient=True`, `claims=0`, `rejected=0`) | **`1.000` (`4/4`)** |
| All E2E Queries | `16` | End-to-end `p50_ms` (retrieval + Vertex AI synthesis + verification) | **`3962.07 ms`** |

---

## 4. Step 3 & Step 4 Architecture: SCN Pipeline, DPDP Redaction & Multi-Tenant RLS

### 4.1 Local DPDP Redaction + SCN Defense Pipeline (`redactor.py`, `analyzer.py`)
1. `POST /scn/analyze` extracts PDF text via `pymupdf` and immediately runs `redact_pii()` locally (`GSTIN`, `PAN`, `EMAIL`, `PHONE`, `DIN`/`RFN`, `TAXPAYER`), replacing PII with `[GSTIN_1]`, `[TAXPAYER_1]`, etc. before Vertex AI sees anything.
2. `parse_notice_metadata()` deterministically extracts Form type (`DRC-01` / `ASMT-10`), `financial_year`, `issue_date`, invoked citations, and runs statutory rules (`SEC_128A_AMNESTY`, `SEC_16_5_RETROSPECTIVE`, `SEC_74A_WRONG_FY`, `LEGACY_73_74_IN_2024_PLUS`, `SEC_74A_LIMITATION`, `SEC_73_LIMITATION_CHECK`).
3. `analyze_notice_text()` runs parallel point-in-time retrieval (`asyncio.gather`) for invoked provisions as of the notice FY plus current relief statutes, then passes the merged context to `draft_scn_reply()` + `verify_claims_against_clauses()`.

### 4.2 Kernel-Enforced Multi-Tenancy (`tenant.py`, `0002_multi_tenant_rls.py`, `0003_rls_app_role.py`)
1. **HS256 Bearer JWT (`auth/tenant.py`):** Embeds `tenant_id`, `role`, and `sub` without external auth dependencies (`AUTH_REQUIRED=true` enforces `401` in production; `POST /auth/token` supports dev tenant switching when `APP_ENV != "production"`).
2. **PostgreSQL Non-Superuser RLS:** Migration `0003_rls_app_role` creates `gst_app_user` (`NOSUPERUSER NOBYPASSRLS`) because container `POSTGRES_USER` (`gst_admin`) is a superuser that bypasses `FORCE ROW LEVEL SECURITY`. Every `tenant_session(tenant_id)` runs `SET LOCAL ROLE gst_app_user` + `set_config('app.current_tenant', :tid, true)`, allowing reads on `public OR tenant_id` and writes strictly on `tenant_id`.
3. **Qdrant & Redis Isolation:** Qdrant filters `tenant_id` via `MatchAny(["public", tenant_id])`; Redis exact & semantic cache keys include `tenant_id`.

### 4.3 Automated CBIC / GST Watcher & HITL Feedback Loop (`cbic_watcher.py`, `0004_cbic_sync_and_feedback.py`)
1. **Zero-LLM Portal & Watch-Folder Diffing (`cbic_watcher.py`):** Scans live GST Council / CBIC endpoints (using `truststore` system SSL + `urljoin` resolution) and `data/raw_pdfs/cbic_watch/`, computes SHA-256 digests against `cbic_sync_items` and `legal_documents`, extracts notification/circular numbers, `w.e.f.` effective dates, and statutory keys (`CGST_SEC_*`, `CGST_RULE_*`), ingests new PDFs into Postgres + Qdrant, creates `AmendmentEdge` links, and invalidates stale Redis cache buckets.
2. **Tenant-Isolated HITL Citation Feedback (`POST/GET/PATCH /feedback/citation`):** Practitioners click **Flag Law / Flag Citation** directly inside [index.html](file:///F:/projects/gst-copilot/src/gst_copilot/ui/index.html) (`outdated_law`, `wrong_citation`, `incomplete_text`, `hallucinated_claim`, `other`). Rows live in `citation_feedback` protected by `FORCE ROW LEVEL SECURITY` (`gst_app_user`), keeping firm audit notes strictly isolated across tenants.

### 4.4 B2B Vendor Contract GST Auditor & Microsoft Word (`Office.js`) Sidebar (`auditor.py`, `word_addin/`)
1. **Contract Extraction & Deterministic Risk Scoring (`auditor.py`):** Parses `.docx` paragraphs + tables (`python-docx`), `.pdf` (`pymupdf`), or plain text, masks PII locally with `redact_pii()`, evaluates 6 commercial/GST rules (`ITC_INDEMNITY_16_2_AA`, `HSN_SAC_RATE_CLARITY`, `EINVOICE_IRN_RULE_48_4`, `RCM_LIABILITY_ALLOCATION`, `ISD_SECTION_20_MANDATE`, `STAMP_DUTY_AND_ARBITRATION_SEAT`), and retrieves statutory authorities in parallel (`retrieve_contract_authorities`). Defaults `use_llm=false` (`model_used="deterministic_audit"`) for zero-credit fast audits, with opt-in Vertex AI memo synthesis.
2. **Embedded Word Workflow (`word_addin/`):** Serves a sideloadable XML add-in (`GET /word-addin/manifest.xml`) and interactive sidebar (`GET /word-addin/taskpane.html`) using `Office.js` `Word.run()` to read highlighted contract text, run live audits, verify GST citations, and insert fallback clauses directly at the cursor inside MS Word (plus standalone browser preview mode).
3. **Cross-OS Containerization (`Dockerfile`, `docker-compose.yml`):** Full `--profile full` multi-container build runs idempotent `alembic upgrade head`, enforces `DATA_DIR=/app/data`, normalizes Windows backslashes (`data\raw_pdfs\...`) cleanly in `get_document_pdf()`, and passes container healthcheck + `AUTH_REQUIRED=true` (`401`/`200`) verification.

---

## 5. Google / Microsoft System & ML Design Interview Q&A

**Q1: Why didn't you use LangChain / CrewAI?**
> Because our control flow is a deterministic DAG (`router` $\rightarrow$ `cache` $\rightarrow$ `hybrid retrieval` $\rightarrow$ `selective rerank` $\rightarrow$ `graph expand` $\rightarrow$ `structured synthesis` $\rightarrow$ `verifier`), not an open-ended agent loop. Writing ~150 lines of typed `asyncio` Python removes hidden prompt bloat, eliminates unnecessary sequential hops, gives sub-millisecond routing, and lets us instrument every stage cleanly with OpenTelemetry.

**Q2: Your ablation shows `hybrid_rerank` was actually slightly *worse* (`0.983` vs `1.000` MRR) and 8x slower than `hybrid_rrf` on `gst_golden_30.jsonl`. Why?**
> Two reasons: (1) our deterministic regex router + BM25 sparse vectors already isolate exact statutory keys like `CGST_RULE_86B`, and (2) `ms-marco-MiniLM-L-6-v2` is trained on web passages, not Indian tax statutes, so it adds ~500–1400 ms on CPU without helping cited queries. However, on our 20-query *conceptual* dataset (no section numbers), the cross-encoder boosted MRR from `0.771` (`hybrid_rrf`) to `0.864` (`+0.093`). That empirical finding led directly to **Adaptive Routing**, which gets `1.000` MRR at `82.6 ms` on cited queries and `0.864` MRR on conceptual queries.

**Q3: How do you prevent your semantic cache from returning the wrong section of law?**
> A naive semantic cache fails on legal text because *"Rule 86A blocking credit ledger"* and *"Rule 86B restriction on credit ledger"* have near-identical dense embeddings (`>0.96` cosine) yet govern completely different rules. We partition Redis semantic cache keys by `(target_date_int, sorted(citation_keys), top_k)` before running NumPy cosine lookup—making cross-section or cross-FY cache poisoning structurally impossible.

**Q4: How do you handle laws that are amended mid-year without re-indexing the entire corpus?**
> Bitemporal modeling across PostgreSQL and Qdrant. Each `ProvisionVersion` stores `(effective_from, effective_to, is_current)`, and Qdrant stores `YYYYMMDD` integer payloads. When a CBIC Notification supersedes a rule (`apply_provision_amendment`), we close the old Postgres rows (`effective_to = new_date - 1 day`), call Qdrant's `set_payload` only on those superseded point IDs (no re-embedding), insert and embed only the new clause, record an `AmendmentEdge`, and invalidate Redis cache buckets.

**Q5: How do you guarantee the LLM doesn't hallucinate citations or numbers?**
> Two layers: (1) Vertex AI structured `responseSchema` forcing every claim to bind to a `chunk_id` and `verbatim_quote` at `temperature=0.0`, followed by (2) a deterministic Python post-verifier (`verifier.py`) that rejects any `chunk_id` outside the retrieved set and scores the quote against normalized PDF text (`min_quote_score=0.72`). In live testing on `Rule 86B`, it caught and dropped 1 ungrounded claim while passing 8 exact verbatim claims (`score=1.0`).

**Q6: Why did you fall back to CPU ONNX on your GTX 1050 Ti instead of forcing CUDA?**
> We benchmarked both. The GTX 1050 Ti is Pascal (`sm_61`, 4 GB VRAM). `onnxruntime-gpu 1.32` requires CUDA 13 (which dropped Pascal), and `cuDNN 9.29` threw `CUDNN_STATUS_EXECUTION_FAILED_CUDART` on `cudnnReduceTensor` on `sm_61`. Multi-threaded INT8 ONNX on CPU executes query embeddings in **~30–40 ms**, which is well inside our latency budget, while keeping automatic `CUDAExecutionProvider` warmup + fallback in `embedder.py` for newer GPUs in production.

**Q7: How would you scale this from 1,000 GST clauses to 10 Million Supreme Court / High Court judgments?**
> 1. **Qdrant Sharding + Binary/Scalar Quantization + HNSW tuning (`m=16, ef_construct=128`)** partitioned by `jurisdiction` / `doc_type` tenant keys so queries touch only relevant shards.
> 2. **GPU Inference Server (`Triton` / `TEI` on L4/T4)** for batched embeddings and cross-encoder reranking (dropping conceptual reranking from ~1.4s CPU to ~20–40 ms GPU).
> 3. **Read Replicas + Redis Cluster** for `AmendmentEdge` graph lookups and distributed exact/semantic caching.
> 4. **Dedicated Legal Cross-Encoder Fine-Tuning:** Fine-tune a lightweight cross-encoder (`bge-reranker-base` / `MiniLM`) on Indian legal `(query, cited_judgment)` pairs using hard negatives (other sections of the same Act) instead of generic MS-MARCO weights.

**Q8: How do you satisfy India's DPDP Act and enterprise law firm security requirements?**
> 1. **Regional Isolation:** Vertex AI Gemini runs in `asia-south1` (Mumbai) via Service Account OAuth2 with Zero Data Retention (never free consumer AI Studio endpoints).
> 2. **Pre-LLM PII Redaction:** User-uploaded notices pass through `redact_pii()` locally (`GSTIN`, `PAN`, `DIN`, `EMAIL`, `PHONE`, `TAXPAYER`) before any external LLM call.
> 3. **Database-Kernel & Vector Tenant Isolation:** PostgreSQL `FORCE ROW LEVEL SECURITY` enforced via `SET LOCAL ROLE gst_app_user` (`NOBYPASSRLS`), paired with Qdrant `MatchAny(["public", tenant_id])` filters, HS256 Bearer JWTs, `tenant_id`-scoped Redis caches, and immutable `query_audit_logs`.

**Q9: Why wasn't `FORCE ROW LEVEL SECURITY` alone enough in PostgreSQL?**
> In PostgreSQL, roles with `SUPERUSER` or `BYPASSRLS` attributes—like the default Docker `POSTGRES_USER` (`gst_admin`)—bypass even `FORCE ROW LEVEL SECURITY`. Creating `gst_app_user` (`NOSUPERUSER NOBYPASSRLS`) and executing `SET LOCAL ROLE gst_app_user` inside `tenant_session()` guarantees PostgreSQL kernel-level tenant isolation without breaking Alembic DDL migrations.
