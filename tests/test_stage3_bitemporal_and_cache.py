"""Stage 3 unit tests for scoped semantic cache, OTel metrics, and McNemar ablation math."""

from __future__ import annotations

import json
from unittest.mock import AsyncMock, MagicMock, patch

from fastapi.testclient import TestClient

from gst_copilot.api.main import app
from gst_copilot.db.qdrant_store import HybridSearchHit
from gst_copilot.evals.runner import exact_mcnemar_pvalue
from gst_copilot.retrieval.search import GSTHybridSearcher
from gst_copilot.retrieval.semantic_cache import SemanticQueryCache
from gst_copilot.telemetry import MetricsCollector, RequestMetric


class _FakeRedis:
    """Minimal async Redis double for testing SemanticQueryCache without network I/O."""

    def __init__(self) -> None:
        self.lists: dict[str, list[str]] = {}
        self.ttls: dict[str, int] = {}

    async def lrange(self, key: str, start: int, end: int) -> list[str]:
        items = self.lists.get(key, [])
        return items[start : end + 1]

    async def lpush(self, key: str, value: str) -> int:
        self.lists.setdefault(key, []).insert(0, value)
        return len(self.lists[key])

    async def ltrim(self, key: str, start: int, end: int) -> bool:
        self.lists[key] = self.lists.get(key, [])[start : end + 1]
        return True

    async def expire(self, key: str, ttl: int) -> bool:
        self.ttls[key] = ttl
        return True


async def test_semantic_cache_hits_paraphrase_and_blocks_cross_section_leakage() -> None:
    redis = _FakeRedis()
    cache = SemanticQueryCache(redis_client=redis, similarity_threshold=0.96)  # type: ignore[arg-type]

    clause_payload = [{"chunk_id": "c_86b_1", "citation_key": "CGST_RULE_86B", "text": "Rule 86B"}]
    base_vec = [1.0, 0.0, 0.0, 0.0]
    await cache.store(
        dense_vector=base_vec,
        target_date_int=None,
        citation_keys=["CGST_RULE_86B"],
        top_k=6,
        clauses=clause_payload,
    )

    # Very close paraphrased vector inside same citation + date scope -> HIT
    paraphrase_vec = [0.99, 0.05, 0.0, 0.0]
    hit, sim = await cache.lookup(
        dense_vector=paraphrase_vec,
        target_date_int=None,
        citation_keys=["CGST_RULE_86B"],
        top_k=6,
    )
    assert hit == clause_payload
    assert sim >= 0.96

    # Identical vector but different citation_key -> MUST MISS (legal guardrail)
    cross_hit, _ = await cache.lookup(
        dense_vector=base_vec,
        target_date_int=None,
        citation_keys=["CGST_RULE_86A"],
        top_k=6,
    )
    assert cross_hit is None

    # Identical vector but historical FY date -> MUST MISS (temporal guardrail)
    hist_hit, _ = await cache.lookup(
        dense_vector=base_vec,
        target_date_int=20220331,
        citation_keys=["CGST_RULE_86B"],
        top_k=6,
    )
    assert hist_hit is None


def test_metrics_collector_computes_percentiles_and_cache_breakdown() -> None:
    mc = MetricsCollector()
    mc.record(
        RequestMetric(
            endpoint="/ask",
            cache_tier="miss",
            total_ms=300.0,
            stages_ms={"embed_ms": 30.0, "rerank_ms": 220.0},
            grounded_ratio=0.9,
        )
    )
    mc.record(
        RequestMetric(
            endpoint="/ask",
            cache_tier="semantic",
            total_ms=35.0,
            stages_ms={"embed_ms": 28.0, "sem_cache_ms": 1.0},
            grounded_ratio=1.0,
        )
    )
    mc.record(
        RequestMetric(
            endpoint="/ask",
            cache_tier="exact",
            total_ms=2.0,
            stages_ms={"cache_ms": 1.5},
            grounded_ratio=1.0,
        )
    )
    snap = mc.snapshot()
    assert snap["requests_recorded"] == 3
    assert snap["cache_breakdown"] == {"exact": 1, "semantic": 1, "miss": 1}
    assert snap["cache_hit_rate"] == 0.667
    assert snap["total_p50_ms"] == 35.0
    assert snap["avg_grounded_ratio"] == 0.967


def test_exact_mcnemar_pvalue_discordant_pairs() -> None:
    baseline = [True, False, False, False, False, False]
    candidate = [True, True, True, True, True, True]
    res = exact_mcnemar_pvalue(baseline, candidate)
    assert res["b_only_baseline"] == 0
    assert res["c_only_candidate"] == 5
    assert res["p_value"] < 0.07


def test_metrics_endpoint_returns_valid_json() -> None:
    with TestClient(app) as client:
        res = client.get("/metrics")
        assert res.status_code == 200
        body = json.loads(res.text)
        assert "cache_hit_rate" in body
        assert "total_p95_ms" in body


async def test_adaptive_router_skips_reranker_for_cited_queries_and_reranks_conceptual() -> None:
    searcher = GSTHybridSearcher(redis_client=None)
    fake_hit = HybridSearchHit(
        chunk_id="c1",
        score=0.04,
        payload={
            "chunk_id": "c1",
            "doc_id": "cgst_igst_2024_05",
            "doc_type": "cgst_rule",
            "citation_key": "CGST_RULE_86B",
            "section_or_rule": "Rule 86B",
            "parent_heading": "Ch X",
            "effective_from": 20210101,
            "effective_to": 99991231,
            "page_no": 230,
            "bboxes": [],
            "text": "Rule 86B restricts credit ledger use.",
        },
    )
    fake_embedder = MagicMock()
    fake_embedder.embed_query.return_value = (
        [0.1, 0.2],
        MagicMock(indices=[1], values=[1.0]),
    )
    fake_embedder.rerank.return_value = [7.5]

    try:
        with (
            patch("gst_copilot.retrieval.search.get_embedder", return_value=fake_embedder),
            patch.object(
                searcher.qdrant, "hybrid_search", new=AsyncMock(return_value=[fake_hit])
            ),
            patch.object(searcher, "_fetch_amendment_edges", new=AsyncMock(return_value={})),
            patch.object(searcher, "_record_audit_log", new=AsyncMock(return_value=None)),
        ):
            cited = await searcher.search("What is Rule 86B?", top_k=3, mode="adaptive")
            assert cited.retrieval_strategy == "hybrid_rrf_cited"
            assert cited.latency_ms["rerank_ms"] == 0.0
            fake_embedder.rerank.assert_not_called()

            conceptual = await searcher.search(
                "Can I pay 100% tax with credit ledger?", top_k=3, mode="adaptive"
            )
            assert conceptual.retrieval_strategy == "hybrid_rerank_conceptual"
            fake_embedder.rerank.assert_called_once()
    finally:
        await searcher.close()
