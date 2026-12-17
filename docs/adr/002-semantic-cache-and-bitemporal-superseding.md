# ADR-002: Scoped Semantic Caching, Bitemporal Superseding, and Paired Ablations

**Status:** Accepted  
**Date:** 2026-12-18  

## Context
As the GST Compliance Copilot moves from retrieval MVP to production-grade SaaS:
1. Paraphrased repeat queries (e.g., *"Rule 86B restrictions"* vs *"electronic credit ledger 1% cash limit Rule 86B"*) miss exact SHA-256 cache keys.
2. Blind semantic caching across different statutory sections (e.g., `Section 16` vs `Section 17`) or different Financial Years (`FY 2021-22` vs current) introduces unacceptable legal risk.
3. Newly notified CBIC amendments must supersede older clause versions without full-corpus re-embedding.

## Decisions
1. **Citation-Scoped Semantic Cache over Stock Redis 7:** Bucket cached NumPy float32 embeddings by `(target_date_int, sorted(citation_keys), top_k)` and require `cosine >= 0.96`. This avoids deploying RediSearch modules while guaranteeing zero cross-section or cross-FY cache leakage.
2. **Bitemporal Version Closing (`apply_provision_amendment`):** Close superseded `ProvisionVersion` rows (`effective_to = new_effective_from - 1 day`, `is_current = False`) and mutate only the matching Qdrant payload (`set_payload`) without re-embedding unchanged clauses.
3. **In-Process OpenTelemetry + Ring-Buffer `/metrics`:** Expose rolling `p50`/`p95` stage latencies, cache tier breakdown, and grounding ratios directly at `GET /metrics` while keeping OTel spans ready for OTLP export.
4. **3-Way Paired Ablation Harness:** Measure `dense_only` vs `hybrid_rrf` vs `hybrid_rerank` over 30 golden GST queries using Recall@6, MRR@6, and exact two-sided McNemar significance testing.
