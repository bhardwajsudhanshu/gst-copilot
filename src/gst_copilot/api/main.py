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
from typing import Annotated, Any

from fastapi import Depends, FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, StreamingResponse
from pydantic import BaseModel, Field
from redis.asyncio import Redis
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from gst_copilot.auth.tenant import TenantContext, create_access_token, get_tenant_context
from gst_copilot.config import get_settings
from gst_copilot.db.models import AmendmentEdge, LegalDocument
from gst_copilot.db.session import get_async_session, get_engine, tenant_session
from gst_copilot.ingestion.embedder import get_embedder
from gst_copilot.ingestion.pipeline import ingest_pdf
from gst_copilot.llm.client import GeminiSynthesisClient
from gst_copilot.notices.analyzer import analyze_notice_text, extract_text_from_pdf_bytes
from gst_copilot.notices.docx_exporter import build_scn_reply_docx
from gst_copilot.privacy.redactor import redact_pii
from gst_copilot.retrieval.search import GSTHybridSearcher
from gst_copilot.telemetry import RequestMetric, get_metrics_collector, init_otel

UI_HTML_PATH = Path(__file__).resolve().parent.parent / "ui" / "index.html"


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

    pdf_path = Path(doc.local_pdf_path)
    if not pdf_path.exists():
        raise HTTPException(status_code=404, detail="Local PDF file missing")

    return FileResponse(path=pdf_path, media_type="application/pdf", filename=f"{doc_id}.pdf")
