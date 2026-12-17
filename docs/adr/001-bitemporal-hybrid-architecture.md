# ADR-001: Bitemporal Hybrid Retrieval Architecture for Indian GST Compliance

**Status:** Accepted  
**Date:** 2026-12-17  

## Context
Generic LLM/RAG pipelines fail on Indian GST compliance for three engineering reasons:
1. **Exact statutory identifiers fail pure dense retrieval:** Queries like `Rule 86B` or `Section 16(2)(aa)` require lexical precision alongside semantic search.
2. **Laws mutate over time:** Notifications and Finance Acts amend sections with specific `effective_date`s and retrospective overrides; flat chunking leaks repealed or future provisions into historical audits (e.g., FY 2021-22).
3. **Trust requires visual verification:** Tax practitioners must verify cited clauses inside the original CBIC PDF, down to page and paragraph coordinates.

## Decision
1. **PostgreSQL 16 (Bitemporal Truth + Graph):** Store `legal_documents`, `provision_versions` (`effective_from`, `effective_to`, `is_current`), `amendment_edges`, and immutable `query_audit_logs`.
2. **Qdrant (Hybrid Dense + BM25 Sparse + INT8 Quantization):** Index both `BAAI/bge-base-en-v1.5` dense vectors and `Qdrant/bm25` sparse vectors with numeric `YYYYMMDD` payload indexes so point-in-time queries filter cleanly at the vector layer via RRF fusion.
3. **Local ONNX Runtime (GTX 1050 Ti / CPU) + PyMuPDF Bounding Boxes:** Keep embeddings, cross-encoder reranking (`BAAI/bge-reranker-base`), and PDF geometry extraction (`[x0, y0, x1, y1]`) local to minimize API cost, respect 4 GB VRAM constraints (`batch_size=8`), and enable instant `pdf.js` clause highlighting.
4. **Redis Exact/Semantic Caching + Deterministic Router:** Parse sections/rules and FY dates in <2ms without LLM round-trips and serve cached frequent statutory lookups in <10ms.
5. **Storage Pinning:** All `.venv`, HuggingFace/FastEmbed caches, raw PDFs, and Docker bind-mount volumes reside strictly on `F:\projects\gst-copilot`.

## Consequences
- Zero external API spend required for indexing, reranking, and retrieval verification.
- Clean separation allows swapping the generation provider from Google AI Studio (dev) to GCP Vertex AI `asia-south1` Mumbai with Zero Data Retention (prod) via a single configuration change.
