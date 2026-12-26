# GST Compliance Copilot

Bitemporal, multi-tenant, citation-locked Indian GST compliance copilot and Show Cause Notice (`DRC-01` / `ASMT-10`) analyzer with hybrid vector+BM25 search, local DPDP PII redaction, and side-by-side `pdf.js` bounding-box highlighting.

## Documentation & Engineering Guides
* [Project Pitch, Business & Problem-Solving Overview](docs/PROJECT_PITCH_AND_OVERVIEW.md)
* [Technical Deep Dive & Google/Microsoft Interview Guide](docs/TECHNICAL_DEEP_DIVE_AND_INTERVIEW_GUIDE.md)
* [3-Minute Live Demo & Interview Pitch Script](docs/DEMO_AND_PITCH_SCRIPT.md)
* [Complete Step-by-Step Build Log & Changelog](docs/BUILD_LOG_AND_CHANGELOG.md)
* Architecture Decision Records: [ADR-001](docs/adr/001-bitemporal-hybrid-architecture.md) | [ADR-002](docs/adr/002-semantic-cache-and-bitemporal-superseding.md) | [ADR-003](docs/adr/003-scn-dpdp-redaction-and-rls-tenancy.md)

## Storage & Cache Isolation (`F:` Drive Only)
All virtual environment packages, model caches (`FASTEMBED_CACHE_PATH`, `HF_HOME`, `TORCH_HOME`), raw PDFs, and Docker bind-mounted databases (`./data/postgres`, `./data/qdrant`, `./data/redis`) are pinned to `F:`.

## Quickstart (VS Code / PowerShell)

```powershell
cd F:\projects\gst-copilot
.\activate_env.ps1

# 1. Start PostgreSQL (5434), Qdrant (6335), and Redis (6381)
docker compose up -d --wait

# 2. Apply bitemporal + multi-tenant RLS migrations
alembic upgrade head

# 3. Drop your GCP project service account JSON into:
#    F:\projects\gst-copilot\credentials\gcp-service-account.json
#    (Authenticates to Vertex AI Gemini in asia-south1 Mumbai; no API key in .env)

# 4. Run full quality & unit test suite (47 tests)
ruff check src tests
mypy src
pytest -v

# 5. Start FastAPI server + Side-by-Side PDF & SCN UI at http://127.0.0.1:8002/
uvicorn gst_copilot.api.main:app --reload --port 8002
```

## Optional OCR Fallback
Scanned/image-only PDF pages can be processed through PyMuPDF's Tesseract OCR fallback when the Tesseract binary and `eng` tessdata are installed and available on `PATH`/`TESSDATA_PREFIX`. This is optional; text-layer PDFs ingest normally without it, while scanned pages log a warning (for example, the front index page in the bundled compilation) and are skipped.

## Full Containerized Stack (Optional)
```powershell
docker compose --profile full up --build -d
```
