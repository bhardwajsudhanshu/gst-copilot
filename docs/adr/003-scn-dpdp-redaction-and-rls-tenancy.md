# ADR-003: Local DPDP PII Redaction, SCN Defense Pipeline, and Non-Superuser Postgres RLS

**Status:** Accepted  
**Date:** 2026-12-18  

## Context
1. CA firms uploading real GST Show Cause Notices (`DRC-01` / `ASMT-10`) cannot leak client GSTINs, PANs, names, or contact details to external LLM endpoints under India's DPDP Act.
2. Multi-tenant B2B deployments require database-enforced isolation so Firm A can never read Firm B's private documents or audit logs while both firms share read-only access to public Indian GST statutes (`tenant_id = 'public'`).
3. In PostgreSQL, connecting solely as the container's `POSTGRES_USER` (`gst_admin`) grants `SUPERUSER` + `BYPASSRLS`, which silently bypasses even `FORCE ROW LEVEL SECURITY`.

## Decisions
1. **Local Pre-LLM PII Redactor (`src/gst_copilot/privacy/redactor.py`):** Mask `GSTIN`, `PAN`, `EMAIL`, `PHONE`, `DIN`/`RFN`, and taxpayer names locally with deterministic placeholders (`[GSTIN_1]`, `[TAXPAYER_1]`) before any retrieval or Vertex AI call.
2. **Deterministic Statutory Checks + Bitemporal Fan-Out (`src/gst_copilot/notices/analyzer.py`):** Extract Form type, Financial Year, issue date, and invoked sections deterministically, run statutory defense checks (`Section 128A` amnesty, `Section 16(5)` retrospective ITC, `Section 74A` FY applicability, `Section 73` limitation baseline), and retrieve invoked law as of the notice FY alongside current relief statutes.
3. **Stateless HS256 JWT + Scoped Caches (`src/gst_copilot/auth/tenant.py`):** Embed `tenant_id` in HS256 Bearer JWTs, propagate `tenant_id` into Qdrant `MatchAny(["public", tenant_id])` payload filters, and partition Redis exact & semantic cache keys by `tenant_id`.
4. **Non-Superuser PostgreSQL Role Enforcement (`0003_rls_app_role.py`, `session.py`):** Create `gst_app_user` (`NOSUPERUSER NOBYPASSRLS`) and execute `SET LOCAL ROLE gst_app_user` + `set_config('app.current_tenant', :tid, true)` inside every `tenant_session()` transaction so PostgreSQL kernel-enforces RLS across `legal_documents`, `provision_versions`, and `query_audit_logs`.
