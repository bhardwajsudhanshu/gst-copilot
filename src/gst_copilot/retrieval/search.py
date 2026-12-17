"""Deterministic query router, Redis exact + semantic cache, Qdrant hybrid, and ONNX reranker."""

from __future__ import annotations

import asyncio
import hashlib
import json
import re
import time
from dataclasses import asdict, dataclass, field
from typing import Any

from opentelemetry import trace
from redis.asyncio import Redis
from sqlalchemy import select

from gst_copilot.config import get_settings
from gst_copilot.db.models import AmendmentEdge, QueryAuditLog
from gst_copilot.db.qdrant_store import QdrantHybridStore
from gst_copilot.db.session import get_session_factory, tenant_session
from gst_copilot.ingestion.embedder import get_embedder
from gst_copilot.retrieval.semantic_cache import SemanticQueryCache

tracer = trace.get_tracer(__name__)

SEC_QUERY_RE = re.compile(
    r"\b(?:section|sec\.?|s\.)\s*(\d+[A-Z]{0,2})(?:\s*\([^)]+\))*\b",
    re.IGNORECASE,
)
RULE_QUERY_RE = re.compile(
    r"\b(?:rule|r\.)\s*(\d+[A-Z]{0,2})(?:\s*\([^)]+\))*\b",
    re.IGNORECASE,
)
FY_RE = re.compile(r"\bFY\s*(20\d{2})\s*[-–/]\s*(\d{2,4})\b", re.IGNORECASE)
EXPLICIT_DATE_RE = re.compile(r"\b(\d{2})[-/](\d{2})[-/](20\d{2})\b")


@dataclass(slots=True)
class ParsedGSTQuery:
    """Deterministic sub-2ms extraction of GST citations and temporal scope."""

    raw_query: str
    citation_keys: list[str] = field(default_factory=list)
    target_date_int: int | None = None
    act_hint: str = "CGST"


@dataclass(slots=True)
class RetrievedClause:
    """Ranked and citation-grounded GST clause with PDF bounding boxes and graph links."""

    chunk_id: str
    doc_id: str
    doc_type: str
    citation_key: str
    section_or_rule: str
    parent_heading: str
    effective_from: int
    effective_to: int
    page_no: int
    bboxes: list[dict[str, Any]]
    text: str
    rrf_score: float
    rerank_score: float
    linked_amendments: list[dict[str, Any]] = field(default_factory=list)


@dataclass(slots=True)
class SearchResponse:
    """Full retrieval payload with stage-by-stage latency telemetry."""

    query: str
    parsed: ParsedGSTQuery
    cache_hit: bool
    latency_ms: dict[str, float]
    clauses: list[RetrievedClause]
    cache_tier: str = "miss"
    semantic_similarity: float | None = None
    retrieval_strategy: str = "hybrid_rrf_cited"


def parse_gst_query(query: str) -> ParsedGSTQuery:
    """Parse Section/Rule citations and Financial Year / date deterministically in <2ms."""
    upper = query.upper()
    act_hint = "IGST" if "IGST" in upper else ("UTGST" if "UTGST" in upper else "CGST")

    citation_keys: list[str] = []
    for match in SEC_QUERY_RE.finditer(query):
        key = f"{act_hint}_SEC_{match.group(1).upper()}"
        if key not in citation_keys:
            citation_keys.append(key)

    for match in RULE_QUERY_RE.finditer(query):
        key = f"{act_hint}_RULE_{match.group(1).upper()}"
        if key not in citation_keys:
            citation_keys.append(key)

    target_date_int: int | None = None
    date_match = EXPLICIT_DATE_RE.search(query)
    if date_match:
        day, month, year = date_match.groups()
        target_date_int = int(f"{year}{month}{day}")
    else:
        fy_match = FY_RE.search(query)
        if fy_match:
            start_yr = int(fy_match.group(1))
            end_part = fy_match.group(2)
            end_yr = (
                int(end_part)
                if len(end_part) == 4
                else (start_yr // 100) * 100 + int(end_part)
            )
            target_date_int = int(f"{end_yr}0331")

    return ParsedGSTQuery(
        raw_query=query,
        citation_keys=citation_keys,
        target_date_int=target_date_int,
        act_hint=act_hint,
    )


class GSTHybridSearcher:
    """Low-latency retrieval: Exact Cache -> Embed -> Semantic Cache -> Qdrant -> Rerank -> PG."""

    def __init__(self, redis_client: Redis | None = None) -> None:
        self.settings = get_settings()
        self.redis = redis_client
        self.semantic_cache = SemanticQueryCache(
            redis_client=redis_client,
            ttl_seconds=self.settings.cache_ttl_seconds,
        )
        self.qdrant = QdrantHybridStore()

    @staticmethod
    def _cache_key(
        query: str, target_date_int: int | None, top_k: int, tenant_id: str = "public"
    ) -> str:
        norm = f"{tenant_id}|{query.strip().lower()}|{target_date_int or 'current'}|{top_k}"
        digest = hashlib.sha256(norm.encode("utf-8")).hexdigest()[:24]
        return f"gst:search:v1:{tenant_id}:{digest}"

    async def _fetch_amendment_edges(
        self, citation_keys: list[str]
    ) -> dict[str, list[dict[str, Any]]]:
        """Fetch linked notifications and circulars for matched provisions."""
        if not citation_keys:
            return {}
        factory = get_session_factory()
        async with factory() as session:
            stmt = (
                select(AmendmentEdge)
                .where(AmendmentEdge.target_citation_key.in_(citation_keys))
                .order_by(AmendmentEdge.effective_date.desc())
            )
            rows = (await session.scalars(stmt)).all()

        by_key: dict[str, list[dict[str, Any]]] = {}
        for row in rows:
            by_key.setdefault(row.target_citation_key, []).append(
                {
                    "source_doc_id": row.source_doc_id,
                    "relation": row.relation,
                    "effective_date": row.effective_date.isoformat(),
                    "notes": row.notes,
                }
            )
        return by_key

    async def _record_audit_log(
        self,
        query: str,
        target_date_int: int,
        cache_hit: bool,
        chunk_ids: list[str],
        latency_ms: dict[str, float],
        tenant_id: str = "public",
    ) -> None:
        """Persist immutable query audit trail asynchronously under tenant RLS scope."""
        async with tenant_session(tenant_id) as session:
            session.add(
                QueryAuditLog(
                    tenant_id=tenant_id,
                    query_text=query,
                    target_date_int=target_date_int,
                    cache_hit=cache_hit,
                    retrieved_chunk_ids=chunk_ids,
                    latency_ms_json=latency_ms,
                    model_used="retrieval_only",
                )
            )

    async def search(
        self,
        query: str,
        top_k: int = 6,
        mode: str = "adaptive",
        use_cache: bool = True,
        as_of_date_int: int | None = None,
        tenant_id: str = "public",
    ) -> SearchResponse:
        """Execute full retrieval pipeline with adaptive routing and exact/semantic caching."""
        t0 = time.perf_counter()
        latency: dict[str, float] = {}

        with tracer.start_as_current_span("gst.search") as span:
            t_route = time.perf_counter()
            parsed = parse_gst_query(query)
            if as_of_date_int is not None:
                parsed.target_date_int = as_of_date_int
            latency["router_ms"] = round((time.perf_counter() - t_route) * 1000, 2)

            if mode == "adaptive":
                effective_mode = "hybrid_rrf" if parsed.citation_keys else "hybrid_rerank"
                strategy = (
                    "hybrid_rrf_cited" if parsed.citation_keys else "hybrid_rerank_conceptual"
                )
            else:
                effective_mode = mode
                strategy = mode

            span.set_attribute("gst.citation_keys", ",".join(parsed.citation_keys))
            span.set_attribute("gst.mode", mode)
            span.set_attribute("gst.strategy", strategy)

            cache_eligible = use_cache and self.redis is not None and mode in (
                "adaptive",
                "hybrid_rerank",
            )
            cache_key = self._cache_key(query, parsed.target_date_int, top_k, tenant_id)
            if cache_eligible and self.redis is not None:
                t_cache = time.perf_counter()
                cached_raw = await self.redis.get(cache_key)
                latency["cache_ms"] = round((time.perf_counter() - t_cache) * 1000, 2)
                if cached_raw:
                    cached = json.loads(cached_raw)
                    clauses = [RetrievedClause(**item) for item in cached["clauses"]]
                    latency["total_ms"] = round((time.perf_counter() - t0) * 1000, 2)
                    await self._record_audit_log(
                        query=query,
                        target_date_int=parsed.target_date_int or 99991231,
                        cache_hit=True,
                        chunk_ids=[c.chunk_id for c in clauses],
                        latency_ms=latency,
                        tenant_id=tenant_id,
                    )
                    return SearchResponse(
                        query=query,
                        parsed=parsed,
                        cache_hit=True,
                        cache_tier="exact",
                        retrieval_strategy=strategy,
                        latency_ms=latency,
                        clauses=clauses,
                    )

            t_embed = time.perf_counter()
            embedder = get_embedder()
            dense_vec, sparse_vec = await asyncio.to_thread(embedder.embed_query, query)
            latency["embed_ms"] = round((time.perf_counter() - t_embed) * 1000, 2)

            if cache_eligible and self.redis is not None:
                t_sem = time.perf_counter()
                sem_clauses, sim = await self.semantic_cache.lookup(
                    dense_vector=dense_vec,
                    target_date_int=parsed.target_date_int,
                    citation_keys=parsed.citation_keys,
                    top_k=top_k,
                    tenant_id=tenant_id,
                )
                latency["sem_cache_ms"] = round((time.perf_counter() - t_sem) * 1000, 2)
                if sem_clauses is not None:
                    clauses = [RetrievedClause(**item) for item in sem_clauses]
                    latency["total_ms"] = round((time.perf_counter() - t0) * 1000, 2)
                    await self._record_audit_log(
                        query=query,
                        target_date_int=parsed.target_date_int or 99991231,
                        cache_hit=True,
                        chunk_ids=[c.chunk_id for c in clauses],
                        latency_ms=latency,
                        tenant_id=tenant_id,
                    )
                    return SearchResponse(
                        query=query,
                        parsed=parsed,
                        cache_hit=True,
                        cache_tier="semantic",
                        semantic_similarity=sim,
                        retrieval_strategy=strategy,
                        latency_ms=latency,
                        clauses=clauses,
                    )

            t_qdrant = time.perf_counter()
            candidate_limit = (
                top_k if effective_mode in ("dense_only", "hybrid_rrf") else max(15, top_k)
            )
            if effective_mode == "dense_only":
                candidates = await self.qdrant.dense_search(
                    dense_vector=dense_vec,
                    target_date_int=parsed.target_date_int,
                    citation_keys=parsed.citation_keys or None,
                    limit=candidate_limit,
                    tenant_id=tenant_id,
                )
                if not candidates and parsed.citation_keys:
                    candidates = await self.qdrant.dense_search(
                        dense_vector=dense_vec,
                        target_date_int=parsed.target_date_int,
                        citation_keys=None,
                        limit=candidate_limit,
                        tenant_id=tenant_id,
                    )
            else:
                candidates = await self.qdrant.hybrid_search(
                    dense_vector=dense_vec,
                    sparse_indices=sparse_vec.indices,
                    sparse_values=sparse_vec.values,
                    target_date_int=parsed.target_date_int,
                    citation_keys=parsed.citation_keys or None,
                    limit=candidate_limit,
                    tenant_id=tenant_id,
                )
                if not candidates and parsed.citation_keys:
                    candidates = await self.qdrant.hybrid_search(
                        dense_vector=dense_vec,
                        sparse_indices=sparse_vec.indices,
                        sparse_values=sparse_vec.values,
                        target_date_int=parsed.target_date_int,
                        citation_keys=None,
                        limit=candidate_limit,
                        tenant_id=tenant_id,
                    )
            latency["qdrant_ms"] = round((time.perf_counter() - t_qdrant) * 1000, 2)

            if not candidates:
                latency["total_ms"] = round((time.perf_counter() - t0) * 1000, 2)
                return SearchResponse(
                    query=query,
                    parsed=parsed,
                    cache_hit=False,
                    cache_tier="miss",
                    retrieval_strategy=strategy,
                    latency_ms=latency,
                    clauses=[],
                )

            if effective_mode == "hybrid_rerank":
                t_rerank = time.perf_counter()
                candidate_texts = [str(c.payload.get("text", "")) for c in candidates]
                rerank_scores = await asyncio.to_thread(embedder.rerank, query, candidate_texts)
                latency["rerank_ms"] = round((time.perf_counter() - t_rerank) * 1000, 2)
                paired = sorted(
                    zip(candidates, rerank_scores, strict=True),
                    key=lambda item: item[1],
                    reverse=True,
                )[:top_k]
            else:
                latency["rerank_ms"] = 0.0
                paired = [(hit, hit.score) for hit in candidates[:top_k]]

            matched_keys = list(
                {
                    str(hit.payload.get("citation_key", ""))
                    for hit, _ in paired
                    if hit.payload.get("citation_key")
                }
            )
            t_graph = time.perf_counter()
            edges_by_key = await self._fetch_amendment_edges(matched_keys)
            latency["graph_ms"] = round((time.perf_counter() - t_graph) * 1000, 2)

            clauses = []
            for hit, r_score in paired:
                p = hit.payload
                ckey = str(p.get("citation_key", ""))
                clauses.append(
                    RetrievedClause(
                        chunk_id=hit.chunk_id,
                        doc_id=str(p.get("doc_id", "")),
                        doc_type=str(p.get("doc_type", "")),
                        citation_key=ckey,
                        section_or_rule=str(p.get("section_or_rule", "")),
                        parent_heading=str(p.get("parent_heading", "")),
                        effective_from=int(p.get("effective_from", 20170701)),
                        effective_to=int(p.get("effective_to", 99991231)),
                        page_no=int(p.get("page_no", 1)),
                        bboxes=list(p.get("bboxes", [])),
                        text=str(p.get("text", "")),
                        rrf_score=round(hit.score, 5),
                        rerank_score=round(r_score, 5),
                        linked_amendments=edges_by_key.get(ckey, []),
                    )
                )

            latency["total_ms"] = round((time.perf_counter() - t0) * 1000, 2)

            if cache_eligible and self.redis is not None and clauses:
                serialized = [asdict(c) for c in clauses]
                await self.redis.setex(
                    cache_key,
                    self.settings.cache_ttl_seconds,
                    json.dumps({"clauses": serialized}),
                )
                await self.semantic_cache.store(
                    dense_vector=dense_vec,
                    target_date_int=parsed.target_date_int,
                    citation_keys=parsed.citation_keys,
                    top_k=top_k,
                    clauses=serialized,
                    tenant_id=tenant_id,
                )

            await self._record_audit_log(
                query=query,
                target_date_int=parsed.target_date_int or 99991231,
                cache_hit=False,
                chunk_ids=[c.chunk_id for c in clauses],
                latency_ms=latency,
                tenant_id=tenant_id,
            )
            return SearchResponse(
                query=query,
                parsed=parsed,
                cache_hit=False,
                cache_tier="miss",
                retrieval_strategy=strategy,
                latency_ms=latency,
                clauses=clauses,
            )

    async def close(self) -> None:
        """Close Qdrant client."""
        await self.qdrant.close()
