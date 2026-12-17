# GST Compliance Copilot (Stage 1 Foundation)

Bitemporal, citation-locked Indian GST compliance retrieval engine built for low-latency verification and zero-bloat production deployment.

## Storage & Cache Isolation (`F:` Drive Only)
All virtual environment packages, model caches (`FASTEMBED_CACHE_PATH`, `HF_HOME`, `TORCH_HOME`), raw PDFs, and Docker bind-mounted databases (`./data/postgres`, `./data/qdrant`, `./data/redis`) are pinned to `F:`.

## Quickstart (VS Code / PowerShell)

```powershell
cd F:\projects\gst-copilot
.\activate_env.ps1

# 1. Start PostgreSQL, Qdrant, and Redis (volumes stored under ./data on F:)
docker compose up -d

# 2. Apply bitemporal database schema
alembic upgrade head

# 3. (Optional for live Gemini) Drop your GCP project service account JSON into:
#    F:\projects\gst-copilot\credentials\gcp-service-account.json
#    (Uses Vertex AI asia-south1 Mumbai with no API key in .env; runs offline extractive fallback if absent)

# 4. Run unit tests
pytest -v

# 5. Start FastAPI server + Side-by-Side PDF UI at http://127.0.0.1:8002/
uvicorn gst_copilot.api.main:app --reload --port 8002
```

## Ingest a GST PDF (Example)

```powershell
python -m gst_copilot.ingestion.pipeline `
  --pdf F:\projects\gst-copilot\data\raw_pdfs\cgst_act_2017.pdf `
  --doc-id cgst_act_2017 `
  --doc-type cgst_act `
  --doc-number "Act No. 12 of 2017" `
  --title "Central Goods and Services Tax Act, 2017" `
  --act-or-rule "CGST Act 2017" `
  --effective-from 2017-07-01
```
