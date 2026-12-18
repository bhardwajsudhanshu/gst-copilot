"""FastAPI serving layer with multi-tenant JWT/RLS, SSE streaming, SCN analyzer, and PDF UI."""

from __future__ import annotations

import json
import re
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import asdict
from datetime import date
from io import BytesIO
from pathlib import Path
from typing import Annotated, Any, Literal
from uuid import UUID

from fastapi import Depends, FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, Response, StreamingResponse
from pydantic import BaseModel, Field
from redis.asyncio import Redis
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from gst_copilot.auth.tenant import TenantContext, create_access_token, get_tenant_context
from gst_copilot.config import get_settings
from gst_copilot.contracts.auditor import (
    audit_contract_structure,
    extract_text_from_contract_bytes,
    retrieve_contract_authorities,
)
from gst_copilot.db.models import AmendmentEdge, CbicSyncItem, CitationFeedback, LegalDocument
from gst_copilot.db.session import get_async_session, get_engine, tenant_session
from gst_copilot.ingestion.cbic_watcher import run_cbic_watch
from gst_copilot.ingestion.embedder import get_embedder
from gst_copilot.ingestion.pipeline import ingest_pdf
from gst_copilot.llm.client import GeminiSynthesisClient, _extractive_fallback
from gst_copilot.llm.verifier import verify_claims_against_clauses
from gst_copilot.notices.analyzer import analyze_notice_text, extract_text_from_pdf_bytes
from gst_copilot.notices.docx_exporter import build_scn_reply_docx
from gst_copilot.privacy.redactor import redact_pii
from gst_copilot.retrieval.search import GSTHybridSearcher
from gst_copilot.telemetry import RequestMetric, get_metrics_collector, init_otel

UI_HTML_PATH = Path(__file__).resolve().parent.parent / "ui" / "index.html"
WORD_ADDIN_DIR = Path(__file__).resolve().parent.parent / "word_addin"


class SearchRequest(BaseModel):
    """Search and /ask payload for GST compliance verification."""

    query: str = Field(..., min_length=2, max_length=1000)
    top_k: int = Field(default=6, ge=1, le=15)
    as_of_date: str | None = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")


class TokenRequest(BaseModel):
    """Development token request for multi-tenant isolation testing."""

    tenant_id: str = Field(..., min_length=2, max_length=64, pattern=r"^[a-zA-Z0-9_-]+$")
    role: str = Field(default="practitioner", max_length=32)
    subject: str = Field(default="ca-demo-user", max_length=64)


class CitationFeedbackRequest(BaseModel):
    """Human-in-the-loop (HITL) citation / outdated-law flag submitted by practitioners."""

    query_text: str = Field(..., min_length=2, max_length=1000)
    chunk_id: str = Field(..., min_length=2, max_length=160)
    citation_label: str = Field(default="", max_length=160)
    reason: Literal[
        "outdated_law", "wrong_citation", "incomplete_text", "hallucinated_claim", "other"
    ] = "wrong_citation"
    notes: str = Field(default="", max_length=1000)


class CitationFeedbackReviewRequest(BaseModel):
    """Admin review status transition for a HITL citation flag."""

    status: Literal["open", "resolved", "dismissed"]


class CbicSyncRunRequest(BaseModel):
    """On-demand CBIC / GST Council watcher trigger ($0 LLM cost)."""

    limit: int = Field(default=6, ge=1, le=25)
    auto_ingest: bool = True
    scan_portals: bool = True
    pdf_urls: list[str] = Field(default_factory=list, max_length=10)


def _parse_as_of_int(as_of_date: str | None) -> int | None:
    return int(as_of_date.replace("-", "")) if as_of_date else None


class AppState:
    """Holds shared long-lived async connections."""

    redis: Redis | None = None
    searcher: GSTHybridSearcher | None = None
    synthesizer: GeminiSynthesisClient | None = None


state = AppState()


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    """Initialize OTel, Redis, Qdrant searcher, and Vertex Gemini synthesizer on startup."""
    init_otel()
    settings = get_settings()
    try:
        state.redis = Redis.from_url(settings.redis_url, decode_responses=True)
        await state.redis.ping()
    except Exception:
        state.redis = None

    state.searcher = GSTHybridSearcher(redis_client=state.redis)
    state.synthesizer = GeminiSynthesisClient(redis_client=state.redis)
    get_embedder().warmup()
    yield

    if state.synthesizer is not None:
        await state.synthesizer.close()
    if state.searcher is not None:
        await state.searcher.close()
    if state.redis is not None:
        await state.redis.aclose()
    await get_engine().dispose()


app = FastAPI(
    title="GST Compliance Copilot API",
    version="0.4.0",
    description="Multi-tenant bitemporal Indian GST compliance copilot with RLS & PDF grounding.",
    lifespan=lifespan,
)


@app.get("/", response_class=HTMLResponse)
async def serve_ui() -> HTMLResponse:
    """Serve the side-by-side PDF bounding-box verification UI."""
    if not UI_HTML_PATH.exists():
        raise HTTPException(status_code=404, detail="UI bundle not found")
    return HTMLResponse(UI_HTML_PATH.read_text(encoding="utf-8"))


@app.post("/auth/token")
async def issue_demo_token(body: TokenRequest) -> dict[str, str]:
    """Issue a signed HS256 JWT for local multi-tenant testing (disabled in production)."""
    settings = get_settings()
    if settings.app_env.lower() == "production":
        raise HTTPException(status_code=403, detail="Token issuer disabled in production")
    token = create_access_token(
        tenant_id=body.tenant_id,
        role=body.role,
        subject=body.subject,
        secret=settings.jwt_secret,
    )
    return {"access_token": token, "token_type": "bearer", "tenant_id": body.tenant_id}


@app.get("/health")
async def health_check(
    session: Annotated[AsyncSession, Depends(get_async_session)],
) -> dict[str, Any]:
    """Verify PostgreSQL, Qdrant, and Redis connectivity."""
    pg_ok = False
    qdrant_ok = False
    redis_ok = False

    try:
        await session.execute(text("SELECT 1"))
        pg_ok = True
    except Exception:
        pg_ok = False

    if state.searcher is not None:
        try:
            await state.searcher.qdrant.client.get_collections()
            qdrant_ok = True
        except Exception:
            qdrant_ok = False

    if state.redis is not None:
        try:
            redis_ok = bool(await state.redis.ping())
        except Exception:
            redis_ok = False

    return {
        "status": "ok" if (pg_ok and qdrant_ok) else "degraded",
        "postgres": pg_ok,
        "qdrant": qdrant_ok,
        "redis": redis_ok,
    }


@app.get("/metrics")
async def get_metrics(
    tenant: Annotated[TenantContext, Depends(get_tenant_context)],
) -> dict[str, Any]:
    """Return rolling p50/p95 stage latencies, cache hit rate, grounding, and daily budget."""
    snap = get_metrics_collector().snapshot()
    snap["tenant_id"] = tenant.tenant_id
    if state.synthesizer is not None:
        snap["budget"] = await state.synthesizer.get_daily_usage()
    return snap


@app.post("/search")
async def search_gst(
    body: SearchRequest,
    tenant: Annotated[TenantContext, Depends(get_tenant_context)],
) -> dict[str, Any]:
    """Run tenant-scoped deterministic router + caches + Qdrant hybrid + PG graph."""
    if state.searcher is None:
        raise HTTPException(status_code=503, detail="Searcher not initialized")

    result = await state.searcher.search(
        query=body.query,
        top_k=body.top_k,
        as_of_date_int=_parse_as_of_int(body.as_of_date),
        tenant_id=tenant.tenant_id,
    )
    get_metrics_collector().record(
        RequestMetric(
            endpoint="/search",
            cache_tier=result.cache_tier,
            total_ms=float(result.latency_ms.get("total_ms", 0.0)),
            stages_ms=result.latency_ms,
        )
    )
    return {
        "tenant_id": tenant.tenant_id,
        "query": result.query,
        "parsed": asdict(result.parsed),
        "cache_hit": result.cache_hit,
        "cache_tier": result.cache_tier,
        "semantic_similarity": result.semantic_similarity,
        "retrieval_strategy": result.retrieval_strategy,
        "latency_ms": result.latency_ms,
        "clauses": [asdict(c) for c in result.clauses],
    }


@app.post("/ask")
async def ask_gst(
    body: SearchRequest,
    tenant: Annotated[TenantContext, Depends(get_tenant_context)],
) -> dict[str, Any]:
    """Run tenant-scoped retrieval + citation-locked synthesis + deterministic verification."""
    if state.searcher is None or state.synthesizer is None:
        raise HTTPException(status_code=503, detail="Services not initialized")

    retrieval = await state.searcher.search(
        query=body.query,
        top_k=body.top_k,
        as_of_date_int=_parse_as_of_int(body.as_of_date),
        tenant_id=tenant.tenant_id,
    )
    synth = await state.synthesizer.synthesize_and_verify(
        query=body.query, clauses=retrieval.clauses
    )
    total_ms = round(retrieval.latency_ms.get("total_ms", 0.0) + synth.llm_ms + synth.verify_ms, 2)
    combined_latency = {
        **retrieval.latency_ms,
        "llm_ms": synth.llm_ms,
        "verify_ms": synth.verify_ms,
        "total_ms": total_ms,
    }
    get_metrics_collector().record(
        RequestMetric(
            endpoint="/ask",
            cache_tier=retrieval.cache_tier,
            total_ms=total_ms,
            stages_ms=combined_latency,
            grounded_ratio=synth.answer.grounded_ratio,
            model_used=synth.model_used,
        )
    )

    return {
        "tenant_id": tenant.tenant_id,
        "query": retrieval.query,
        "parsed": asdict(retrieval.parsed),
        "cache_hit": retrieval.cache_hit and synth.llm_cache_hit,
        "cache_tier": retrieval.cache_tier,
        "semantic_similarity": retrieval.semantic_similarity,
        "retrieval_strategy": retrieval.retrieval_strategy,
        "model_used": synth.model_used,
        "latency_ms": combined_latency,
        "answer": asdict(synth.answer),
        "clauses": [asdict(c) for c in retrieval.clauses],
    }


@app.post("/ask/stream")
async def ask_gst_stream(
    body: SearchRequest,
    tenant: Annotated[TenantContext, Depends(get_tenant_context)],
) -> StreamingResponse:
    """Stream tenant-scoped verified PDF clauses immediately via SSE, then verified synthesis."""
    if state.searcher is None or state.synthesizer is None:
        raise HTTPException(status_code=503, detail="Services not initialized")

    searcher = state.searcher
    synthesizer = state.synthesizer

    async def event_generator() -> AsyncIterator[str]:
        retrieval = await searcher.search(
            query=body.query,
            top_k=body.top_k,
            as_of_date_int=_parse_as_of_int(body.as_of_date),
            tenant_id=tenant.tenant_id,
        )
        sources_payload = {
            "tenant_id": tenant.tenant_id,
            "query": retrieval.query,
            "parsed": asdict(retrieval.parsed),
            "cache_hit": retrieval.cache_hit,
            "cache_tier": retrieval.cache_tier,
            "semantic_similarity": retrieval.semantic_similarity,
            "retrieval_strategy": retrieval.retrieval_strategy,
            "latency_ms": retrieval.latency_ms,
            "clauses": [asdict(c) for c in retrieval.clauses],
        }
        yield f"event: sources\ndata: {json.dumps(sources_payload)}\n\n"

        synth = await synthesizer.synthesize_and_verify(
            query=body.query, clauses=retrieval.clauses
        )
        total_ms = round(
            retrieval.latency_ms.get("total_ms", 0.0) + synth.llm_ms + synth.verify_ms, 2
        )
        combined_latency = {
            **retrieval.latency_ms,
            "llm_ms": synth.llm_ms,
            "verify_ms": synth.verify_ms,
            "total_ms": total_ms,
        }
        get_metrics_collector().record(
            RequestMetric(
                endpoint="/ask/stream",
                cache_tier=retrieval.cache_tier,
                total_ms=total_ms,
                stages_ms=combined_latency,
                grounded_ratio=synth.answer.grounded_ratio,
                model_used=synth.model_used,
            )
        )
        answer_payload = {
            "tenant_id": tenant.tenant_id,
            "cache_hit": retrieval.cache_hit and synth.llm_cache_hit,
            "cache_tier": retrieval.cache_tier,
            "semantic_similarity": retrieval.semantic_similarity,
            "retrieval_strategy": retrieval.retrieval_strategy,
            "model_used": synth.model_used,
            "latency_ms": combined_latency,
            "answer": asdict(synth.answer),
        }
        yield f"event: answer\ndata: {json.dumps(answer_payload)}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")


@app.post("/scn/analyze")
async def analyze_scn(
    tenant: Annotated[TenantContext, Depends(get_tenant_context)],
    file: Annotated[UploadFile | None, File()] = None,
    notice_text: Annotated[str | None, Form()] = None,
) -> dict[str, Any]:
    """Redact PII locally, check statutory time-bars/amnesty, and draft citation-locked reply."""
    if state.searcher is None or state.synthesizer is None:
        raise HTTPException(status_code=503, detail="Services not initialized")

    raw_text = (notice_text or "").strip()
    if file is not None:
        pdf_bytes = await file.read()
        if not pdf_bytes:
            raise HTTPException(status_code=400, detail="Uploaded file is empty")
        extracted = extract_text_from_pdf_bytes(pdf_bytes)
        raw_text = f"{raw_text}\n{extracted}".strip() if raw_text else extracted

    if len(raw_text) < 20:
        raise HTTPException(
            status_code=400,
            detail="Provide a valid notice PDF or at least 20 characters of notice_text.",
        )

    redaction = redact_pii(raw_text)
    meta, clauses, ret_timing = await analyze_notice_text(
        redacted_text=redaction.redacted_text,
        searcher=state.searcher,
        tenant_id=tenant.tenant_id,
    )
    stat_summary = (
        "\n".join(
            f"- [{c.severity.upper()}] {c.title} ({c.citation_key}): {c.explanation}"
            for c in meta.statutory_checks
        )
        or "No automated statutory flags triggered."
    )

    synth = await state.synthesizer.draft_scn_reply(
        redacted_notice=redaction.redacted_text,
        statutory_summary=stat_summary,
        clauses=clauses,
    )
    total_ms = round(
        float(ret_timing.get("retrieval_total_ms", 0.0)) + synth.llm_ms + synth.verify_ms, 2
    )
    latency = {
        **ret_timing,
        "llm_ms": synth.llm_ms,
        "verify_ms": synth.verify_ms,
        "total_ms": total_ms,
    }
    get_metrics_collector().record(
        RequestMetric(
            endpoint="/scn/analyze",
            cache_tier="miss",
            total_ms=total_ms,
            stages_ms=latency,
            grounded_ratio=synth.answer.grounded_ratio,
            model_used=synth.model_used,
        )
    )

    return {
        "tenant_id": tenant.tenant_id,
        "redaction": {
            "total_redacted": redaction.total_redacted,
            "counts": redaction.counts,
            "redacted_preview": redaction.redacted_text[:1200],
        },
        "metadata": asdict(meta),
        "model_used": synth.model_used,
        "latency_ms": latency,
        "answer": asdict(synth.answer),
        "clauses": [asdict(c) for c in clauses],
    }


@app.post("/scn/export-docx")
async def export_scn_docx(
    payload: dict[str, Any],
    tenant: Annotated[TenantContext, Depends(get_tenant_context)],
) -> StreamingResponse:
    """Export an analyzed SCN reply payload as a formatted Microsoft Word (.docx) draft."""
    if "answer" not in payload or "metadata" not in payload:
        raise HTTPException(status_code=400, detail="Invalid SCN payload for .docx export")
    payload_with_tenant = {**payload, "tenant_id": tenant.tenant_id}
    docx_bytes = build_scn_reply_docx(payload_with_tenant)
    meta = payload.get("metadata", {})
    form_slug = re.sub(r"[^A-Za-z0-9_-]+", "_", str(meta.get("form_type", "SCN")))
    fy_slug = re.sub(r"[^A-Za-z0-9_-]+", "_", str(meta.get("financial_year") or "FY"))
    filename = f"GST_Reply_{form_slug}_{fy_slug}.docx"
    return StreamingResponse(
        BytesIO(docx_bytes),
        media_type=(
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        ),
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@app.get("/documents")
async def list_documents(
    tenant: Annotated[TenantContext, Depends(get_tenant_context)],
) -> dict[str, Any]:
    """List public and tenant-private GST documents visible under PostgreSQL RLS."""
    async with tenant_session(tenant.tenant_id) as session:
        rows = (
            await session.scalars(
                select(LegalDocument).order_by(LegalDocument.created_at.desc()).limit(100)
            )
        ).all()
    return {
        "tenant_id": tenant.tenant_id,
        "count": len(rows),
        "documents": [
            {
                "doc_id": r.doc_id,
                "tenant_id": r.tenant_id,
                "doc_type": r.doc_type,
                "doc_number": r.doc_number,
                "title": r.title,
                "effective_date": r.effective_date.isoformat() if r.effective_date else None,
            }
            for r in rows
        ],
    }


@app.post("/documents/upload")
async def upload_tenant_document(
    tenant: Annotated[TenantContext, Depends(get_tenant_context)],
    file: Annotated[UploadFile, File()],
    title: Annotated[str, Form()] = "",
    doc_type: Annotated[str, Form()] = "circular",
    act_or_rule: Annotated[str, Form()] = "Firm Tax Playbook",
    effective_from: Annotated[str, Form()] = "",
) -> dict[str, Any]:
    """Ingest a private tenant PDF (RLS + Qdrant tenant_id isolated) on F: storage."""
    settings = get_settings()
    if settings.app_env.lower() == "production" and tenant.tenant_id == "public":
        raise HTTPException(
            status_code=403, detail="Authenticated firm tenant required for uploads"
        )

    filename = file.filename or "document.pdf"
    if not filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only .pdf files are supported")

    pdf_bytes = await file.read()
    if not pdf_bytes:
        raise HTTPException(status_code=400, detail="Uploaded PDF is empty")

    eff_date = date.fromisoformat(effective_from) if effective_from.strip() else date.today()
    stem_slug = re.sub(r"[^a-z0-9_]+", "_", Path(filename).stem.lower()).strip("_")[:60]
    doc_id = f"{tenant.tenant_id}_{stem_slug}_{eff_date.strftime('%Y%m%d')}"[:120]

    tenant_dir = settings.raw_pdf_dir / "tenants" / tenant.tenant_id
    tenant_dir.mkdir(parents=True, exist_ok=True)
    dest_path = tenant_dir / f"{doc_id}.pdf"
    dest_path.write_bytes(pdf_bytes)

    ingested = await ingest_pdf(
        pdf_path=dest_path,
        doc_id=doc_id,
        doc_type=doc_type,
        doc_number=Path(filename).stem,
        title=title.strip() or Path(filename).stem.replace("_", " "),
        act_or_rule=act_or_rule,
        effective_from=eff_date,
        replace_existing=True,
        tenant_id=tenant.tenant_id,
    )
    if state.searcher is not None:
        await state.searcher.semantic_cache.invalidate_all()

    return {
        "status": "ok",
        "tenant_id": tenant.tenant_id,
        "doc_id": doc_id,
        "chunks_indexed": ingested,
        "stored_path": str(dest_path),
    }


@app.get("/amendments/{citation_key}")
async def get_amendments(
    citation_key: str,
    session: Annotated[AsyncSession, Depends(get_async_session)],
) -> dict[str, Any]:
    """Return all CBIC notification amendment edges targeting a GST provision."""
    rows = (
        await session.scalars(
            select(AmendmentEdge)
            .where(AmendmentEdge.target_citation_key == citation_key.upper())
            .order_by(AmendmentEdge.effective_date.desc())
        )
    ).all()
    return {
        "citation_key": citation_key.upper(),
        "count": len(rows),
        "amendments": [
            {
                "source_doc_id": r.source_doc_id,
                "relation": r.relation,
                "effective_date": r.effective_date.isoformat(),
                "notes": r.notes,
            }
            for r in rows
        ],
    }


@app.get("/documents/{doc_id}/pdf")
async def get_document_pdf(
    doc_id: str,
    tenant: Annotated[TenantContext, Depends(get_tenant_context)],
) -> FileResponse:
    """Serve source government or tenant PDF under PostgreSQL RLS isolation."""
    async with tenant_session(tenant.tenant_id) as session:
        doc = await session.scalar(select(LegalDocument).where(LegalDocument.doc_id == doc_id))

    if doc is None:
        raise HTTPException(status_code=404, detail="Document not found")

    norm_rel = doc.local_pdf_path.replace("\\", "/")
    pdf_path = Path(norm_rel)
    if not pdf_path.exists():
        marker = "/data/"
        if marker in norm_rel:
            sub = norm_rel.split(marker, 1)[1]
            pdf_path = get_settings().data_dir / sub
        elif norm_rel.startswith("data/"):
            pdf_path = get_settings().data_dir / norm_rel[len("data/") :]
    if not pdf_path.exists():
        raise HTTPException(status_code=404, detail="Local PDF file missing")

    return FileResponse(path=pdf_path, media_type="application/pdf", filename=f"{doc_id}.pdf")


@app.post("/feedback/citation")
async def submit_citation_feedback(
    body: CitationFeedbackRequest,
    tenant: Annotated[TenantContext, Depends(get_tenant_context)],
) -> dict[str, Any]:
    """Record a Human-in-the-Loop citation or outdated-law flag under tenant RLS."""
    async with tenant_session(tenant.tenant_id) as session:
        row = CitationFeedback(
            tenant_id=tenant.tenant_id,
            query_text=body.query_text,
            chunk_id=body.chunk_id,
            citation_label=body.citation_label,
            reason=body.reason,
            notes=body.notes,
            status="open",
        )
        session.add(row)
        await session.flush()
        feedback_id = str(row.feedback_id)
        review_status = row.status

    return {
        "status": "ok",
        "feedback_id": feedback_id,
        "tenant_id": tenant.tenant_id,
        "review_status": review_status,
    }


@app.get("/feedback/citation")
async def list_citation_feedback(
    tenant: Annotated[TenantContext, Depends(get_tenant_context)],
    status_filter: str | None = None,
) -> dict[str, Any]:
    """List HITL citation flags visible to the authenticated tenant (RLS-isolated)."""
    async with tenant_session(tenant.tenant_id) as session:
        stmt = select(CitationFeedback).order_by(CitationFeedback.created_at.desc()).limit(50)
        if status_filter:
            stmt = stmt.where(CitationFeedback.status == status_filter)
        rows = (await session.scalars(stmt)).all()

    return {
        "tenant_id": tenant.tenant_id,
        "count": len(rows),
        "items": [
            {
                "feedback_id": str(r.feedback_id),
                "tenant_id": r.tenant_id,
                "query_text": r.query_text,
                "chunk_id": r.chunk_id,
                "citation_label": r.citation_label,
                "reason": r.reason,
                "notes": r.notes,
                "status": r.status,
                "reviewed_by": r.reviewed_by,
                "created_at": r.created_at.isoformat() if r.created_at else None,
            }
            for r in rows
        ],
    }


@app.patch("/feedback/citation/{feedback_id}")
async def review_citation_feedback(
    feedback_id: str,
    body: CitationFeedbackReviewRequest,
    tenant: Annotated[TenantContext, Depends(get_tenant_context)],
) -> dict[str, Any]:
    """Transition a HITL citation flag status (open/resolved/dismissed) within tenant scope."""
    try:
        parsed_id = UUID(feedback_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Invalid feedback_id UUID") from exc

    async with tenant_session(tenant.tenant_id) as session:
        row = await session.scalar(
            select(CitationFeedback).where(CitationFeedback.feedback_id == parsed_id)
        )
        if row is None:
            raise HTTPException(status_code=404, detail="Citation feedback entry not found")
        row.status = body.status
        row.reviewed_by = tenant.subject
        await session.flush()

    return {
        "status": "ok",
        "feedback_id": feedback_id,
        "review_status": body.status,
        "reviewed_by": tenant.subject,
    }


@app.get("/sync/cbic")
async def list_cbic_sync_items(
    tenant: Annotated[TenantContext, Depends(get_tenant_context)],
) -> dict[str, Any]:
    """List recently discovered and synced CBIC / GST Council regulatory updates."""
    async with tenant_session(tenant.tenant_id) as session:
        rows = (
            await session.scalars(
                select(CbicSyncItem).order_by(CbicSyncItem.discovered_at.desc()).limit(50)
            )
        ).all()

    return {
        "count": len(rows),
        "items": [
            {
                "sync_id": str(r.sync_id),
                "source_portal": r.source_portal,
                "source_url": r.source_url,
                "doc_id": r.doc_id,
                "doc_number": r.doc_number,
                "title": r.title,
                "effective_date": r.effective_date.isoformat() if r.effective_date else None,
                "target_citations": r.target_citations,
                "chunks_indexed": r.chunks_indexed,
                "status": r.status,
                "error_message": r.error_message,
                "discovered_at": r.discovered_at.isoformat() if r.discovered_at else None,
            }
            for r in rows
        ],
    }


@app.post("/sync/cbic/run")
async def trigger_cbic_sync(
    body: CbicSyncRunRequest,
    tenant: Annotated[TenantContext, Depends(get_tenant_context)],
) -> dict[str, Any]:
    """Run CBIC/GST portal + watch-dir diff sync ($0 LLM cost) and invalidate search cache."""
    cache = state.searcher.semantic_cache if state.searcher is not None else None
    summary = await run_cbic_watch(
        limit=body.limit,
        auto_ingest=body.auto_ingest,
        scan_portals=body.scan_portals,
        pdf_urls=body.pdf_urls or None,
        redis_cache=cache,
    )
    return {"tenant_id": tenant.tenant_id, **summary}


@app.get("/word-addin/taskpane.html", response_class=HTMLResponse)
async def serve_word_taskpane() -> HTMLResponse:
    """Serve the Office.js Microsoft Word taskpane add-in UI."""
    pane_path = WORD_ADDIN_DIR / "taskpane.html"
    if not pane_path.exists():
        raise HTTPException(status_code=404, detail="Word taskpane bundle not found")
    return HTMLResponse(pane_path.read_text(encoding="utf-8"))


@app.get("/word-addin/manifest.xml")
async def serve_word_manifest() -> Response:
    """Serve the sideloadable Microsoft Word Add-in XML manifest."""
    manifest_path = WORD_ADDIN_DIR / "manifest.xml"
    if not manifest_path.exists():
        raise HTTPException(status_code=404, detail="Word manifest.xml not found")
    return Response(
        content=manifest_path.read_text(encoding="utf-8"),
        media_type="application/xml",
        headers={"Content-Disposition": 'attachment; filename="gst-copilot-word-manifest.xml"'},
    )


@app.get("/word-addin/icon-{size}.png")
async def serve_word_icon(size: int) -> Response:
    """Serve clean branded 32px/64px PNG icons required by Microsoft Office Add-in manifests."""
    from PIL import Image, ImageDraw

    dim = 64 if size >= 64 else 32
    img = Image.new("RGBA", (dim, dim), (15, 23, 42, 255))
    draw = ImageDraw.Draw(img)
    pad = max(2, dim // 10)
    draw.rounded_rectangle(
        (pad, pad, dim - pad, dim - pad),
        radius=max(4, dim // 5),
        outline=(56, 189, 248, 255),
        width=max(2, dim // 16),
    )
    draw.rectangle(
        (dim // 4, dim // 3, (dim * 3) // 4, (dim * 2) // 5), fill=(34, 197, 94, 255)
    )
    draw.rectangle(
        (dim // 4, dim // 2, (dim * 2) // 3, (dim * 3) // 5), fill=(56, 189, 248, 255)
    )
    buf = BytesIO()
    img.save(buf, format="PNG")
    return Response(content=buf.getvalue(), media_type="image/png")


@app.post("/contracts/audit")
async def audit_contract(
    tenant: Annotated[TenantContext, Depends(get_tenant_context)],
    file: Annotated[UploadFile | None, File()] = None,
    contract_text: Annotated[str | None, Form()] = None,
    use_llm: Annotated[bool, Form()] = False,
) -> dict[str, Any]:
    """Redact contract PII locally, flag GST/commercial risks, and ground in statutes."""
    if state.searcher is None or state.synthesizer is None:
        raise HTTPException(status_code=503, detail="Services not initialized")

    raw_text = (contract_text or "").strip()
    if file is not None:
        file_bytes = await file.read()
        if not file_bytes:
            raise HTTPException(status_code=400, detail="Uploaded contract file is empty")
        try:
            fname = file.filename or "contract.pdf"
            extracted = extract_text_from_contract_bytes(file_bytes, fname)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        raw_text = f"{raw_text}\n{extracted}".strip() if raw_text else extracted

    if len(raw_text) < 20:
        raise HTTPException(
            status_code=400,
            detail="Provide a .docx/.pdf contract or at least 20 characters of contract_text.",
        )

    redaction = redact_pii(raw_text)
    meta = audit_contract_structure(redaction.redacted_text)
    clauses, ret_timing = await retrieve_contract_authorities(
        meta=meta, searcher=state.searcher, tenant_id=tenant.tenant_id
    )

    if use_llm:
        findings_digest = "\n".join(
            f"- [{f.severity.upper()}] {f.title} ({f.citation_key}): {f.finding}"
            for f in meta.findings
        )
        prompt = (
            "Review this REDACTED Indian vendor contract for GST & commercial compliance risks "
            "using ONLY the provided verified statutory clauses. Summarize urgent redlines in "
            "`summary` and cite exact supporting statutory clauses in `claims`.\n\n"
            f"Automated Audit Findings:\n{findings_digest}\n\n"
            f"Redacted Contract Excerpt:\n{redaction.redacted_text[:3500]}"
        )
        synth = await state.synthesizer.synthesize_and_verify(query=prompt, clauses=clauses)
        answer_dict = asdict(synth.answer)
        model_used = synth.model_used
        llm_ms = synth.llm_ms
        verify_ms = synth.verify_ms
    else:
        _, drafts_fb = _extractive_fallback(clauses)
        high_cnt = sum(1 for f in meta.findings if f.severity == "high")
        med_cnt = sum(1 for f in meta.findings if f.severity == "medium")
        summary_txt = (
            f"Deterministic Audit ({meta.contract_type}): Risk Score {meta.risk_score}/100 "
            f"({high_cnt} high, {med_cnt} medium). Retrieved {len(clauses)} verified GST "
            "statutory authorities with zero LLM credit spend."
        )
        verified = verify_claims_against_clauses(
            summary=summary_txt,
            draft_claims=drafts_fb,
            clauses=clauses,
            insufficient_source_flag=False,
        )
        answer_dict = asdict(verified)
        model_used = "deterministic_audit"
        llm_ms = 0.0
        verify_ms = 0.5

    total_ms = round(float(ret_timing.get("retrieval_total_ms", 0.0)) + llm_ms + verify_ms, 2)
    latency = {**ret_timing, "llm_ms": llm_ms, "verify_ms": verify_ms, "total_ms": total_ms}
    get_metrics_collector().record(
        RequestMetric(
            endpoint="/contracts/audit",
            cache_tier="miss",
            total_ms=total_ms,
            stages_ms=latency,
            grounded_ratio=answer_dict.get("grounded_ratio"),
            model_used=model_used,
        )
    )

    return {
        "tenant_id": tenant.tenant_id,
        "redaction": {"counts": redaction.counts, "total_redacted": redaction.total_redacted},
        "metadata": {
            "contract_type": meta.contract_type,
            "risk_score": meta.risk_score,
            "detected_topics": meta.detected_topics,
            "findings": [asdict(f) for f in meta.findings],
        },
        "model_used": model_used,
        "latency_ms": latency,
        "answer": answer_dict,
        "clauses": [asdict(c) for c in clauses],
    }
