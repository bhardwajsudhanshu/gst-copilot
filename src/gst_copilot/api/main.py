"""FastAPI serving layer with SSE streaming, semantic cache, OTel /metrics, and PDF viewer."""

from __future__ import annotations

import json
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import asdict
from pathlib import Path
from typing import Annotated, Any

from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import FileResponse, HTMLResponse, StreamingResponse
from pydantic import BaseModel, Field
from redis.asyncio import Redis
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from gst_copilot.config import get_settings
from gst_copilot.db.models import AmendmentEdge, LegalDocument
from gst_copilot.db.session import get_async_session, get_engine
from gst_copilot.ingestion.embedder import get_embedder
from gst_copilot.llm.client import GeminiSynthesisClient
from gst_copilot.retrieval.search import GSTHybridSearcher
from gst_copilot.telemetry import RequestMetric, get_metrics_collector, init_otel

UI_HTML_PATH = Path(__file__).resolve().parent.parent / "ui" / "index.html"


class SearchRequest(BaseModel):
    """Search and /ask payload for GST compliance verification."""

    query: str = Field(..., min_length=2, max_length=1000)
    top_k: int = Field(default=6, ge=1, le=15)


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
    version="0.3.0",
    description="Bitemporal Indian GST hybrid retrieval, citation verification, and OTel metrics.",
    lifespan=lifespan,
)


@app.get("/", response_class=HTMLResponse)
async def serve_ui() -> HTMLResponse:
    """Serve the side-by-side PDF bounding-box verification UI."""
    if not UI_HTML_PATH.exists():
        raise HTTPException(status_code=404, detail="UI bundle not found")
    return HTMLResponse(UI_HTML_PATH.read_text(encoding="utf-8"))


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
async def get_metrics() -> dict[str, Any]:
    """Return rolling p50/p95 stage latencies, cache hit rate, and grounding scores."""
    return get_metrics_collector().snapshot()


@app.post("/search")
async def search_gst(body: SearchRequest) -> dict[str, Any]:
    """Run deterministic router + caches + Qdrant hybrid + ONNX rerank + PG graph."""
    if state.searcher is None:
        raise HTTPException(status_code=503, detail="Searcher not initialized")

    result = await state.searcher.search(query=body.query, top_k=body.top_k)
    get_metrics_collector().record(
        RequestMetric(
            endpoint="/search",
            cache_tier=result.cache_tier,
            total_ms=float(result.latency_ms.get("total_ms", 0.0)),
            stages_ms=result.latency_ms,
        )
    )
    return {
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
async def ask_gst(body: SearchRequest) -> dict[str, Any]:
    """Run retrieval plus citation-locked LLM synthesis and deterministic quote verification."""
    if state.searcher is None or state.synthesizer is None:
        raise HTTPException(status_code=503, detail="Services not initialized")

    retrieval = await state.searcher.search(query=body.query, top_k=body.top_k)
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
async def ask_gst_stream(body: SearchRequest) -> StreamingResponse:
    """Stream verified PDF clauses immediately via SSE, followed by verified synthesis."""
    if state.searcher is None or state.synthesizer is None:
        raise HTTPException(status_code=503, detail="Services not initialized")

    searcher = state.searcher
    synthesizer = state.synthesizer

    async def event_generator() -> AsyncIterator[str]:
        retrieval = await searcher.search(query=body.query, top_k=body.top_k)
        sources_payload = {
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
            "cache_hit": retrieval.cache_hit and synth.llm_cache_hit,
            "cache_tier": retrieval.cache_tier,
            "semantic_similarity": retrieval.semantic_similarity,
            "model_used": synth.model_used,
            "latency_ms": combined_latency,
            "answer": asdict(synth.answer),
        }
        yield f"event: answer\ndata: {json.dumps(answer_payload)}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")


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
    session: Annotated[AsyncSession, Depends(get_async_session)],
) -> FileResponse:
    """Serve source government PDF for side-by-side pdf.js bounding-box viewer."""
    doc = await session.scalar(select(LegalDocument).where(LegalDocument.doc_id == doc_id))
    if doc is None:
        raise HTTPException(status_code=404, detail="Document not found")

    pdf_path = Path(doc.local_pdf_path)
    if not pdf_path.exists():
        raise HTTPException(status_code=404, detail="Local PDF file missing")

    return FileResponse(path=pdf_path, media_type="application/pdf", filename=f"{doc_id}.pdf")
