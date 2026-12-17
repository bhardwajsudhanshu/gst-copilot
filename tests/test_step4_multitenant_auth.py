"""Step 4 unit tests for HS256 JWT multi-tenancy, auth enforcement, and cache isolation."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi.testclient import TestClient

from gst_copilot.api.main import app, state
from gst_copilot.auth.tenant import create_access_token, verify_access_token
from gst_copilot.db.qdrant_store import QdrantHybridStore
from gst_copilot.retrieval.search import ParsedGSTQuery, SearchResponse
from gst_copilot.retrieval.semantic_cache import SemanticQueryCache
from tests.test_stage3_bitemporal_and_cache import _FakeRedis


def test_hs256_jwt_roundtrip_and_tamper_rejection() -> None:
    token = create_access_token(
        tenant_id="firm_sharma_ca",
        role="partner",
        subject="sharma@firm.in",
        secret="unit-test-secret",
        ttl_seconds=3600,
    )
    ctx = verify_access_token(token, secret="unit-test-secret")
    assert ctx.tenant_id == "firm_sharma_ca"
    assert ctx.role == "partner"
    assert ctx.subject == "sharma@firm.in"

    with pytest.raises(ValueError, match="Invalid JWT signature"):
        verify_access_token(token, secret="wrong-secret")

    expired = create_access_token(
        tenant_id="firm_sharma_ca",
        secret="unit-test-secret",
        ttl_seconds=-10,
    )
    with pytest.raises(ValueError, match="JWT expired"):
        verify_access_token(expired, secret="unit-test-secret")


def test_qdrant_filter_includes_public_plus_tenant_scope() -> None:
    f_pub = QdrantHybridStore._build_filter(None, None, None, tenant_id="public")
    assert f_pub is not None
    assert f_pub.must is not None
    assert f_pub.must[0].key == "tenant_id"
    assert f_pub.must[0].match.any == ["public"]  # type: ignore[union-attr]

    f_firm = QdrantHybridStore._build_filter(None, None, None, tenant_id="firm_sharma_ca")
    assert f_firm is not None
    assert f_firm.must is not None
    assert f_firm.must[0].match.any == ["public", "firm_sharma_ca"]  # type: ignore[union-attr]


async def test_semantic_cache_isolates_tenants() -> None:
    redis = _FakeRedis()
    cache = SemanticQueryCache(redis_client=redis, similarity_threshold=0.96)  # type: ignore[arg-type]
    vec = [1.0, 0.0, 0.0]
    await cache.store(
        dense_vector=vec,
        target_date_int=None,
        citation_keys=[],
        top_k=3,
        clauses=[{"chunk_id": "firm_a_secret", "text": "Firm A private memo"}],
        tenant_id="firm_a",
    )

    hit_a, _ = await cache.lookup(vec, None, [], 3, tenant_id="firm_a")
    hit_b, _ = await cache.lookup(vec, None, [], 3, tenant_id="firm_b")
    assert hit_a is not None
    assert hit_b is None


def test_auth_required_enforces_bearer_jwt_and_propagates_tenant() -> None:
    mock_res = SearchResponse(
        query="Rule 86B",
        parsed=ParsedGSTQuery(raw_query="Rule 86B", citation_keys=["CGST_RULE_86B"]),
        cache_hit=False,
        latency_ms={"router_ms": 0.02, "total_ms": 5.0},
        clauses=[],
    )

    with TestClient(app) as client:
        orig_searcher = state.searcher
        orig_auth_req = None
        try:
            from gst_copilot.config import get_settings

            settings = get_settings()
            orig_auth_req = settings.auth_required
            settings.auth_required = True

            mock_searcher = MagicMock()
            mock_searcher.search = AsyncMock(return_value=mock_res)
            state.searcher = mock_searcher

            # Missing token -> 401
            unauth = client.post("/search", json={"query": "Rule 86B"})
            assert unauth.status_code == 401

            # Mint token -> 200 and tenant_id propagated
            tok_res = client.post("/auth/token", json={"tenant_id": "firm_mehta_tax"})
            assert tok_res.status_code == 200
            token = tok_res.json()["access_token"]

            authed = client.post(
                "/search",
                json={"query": "Rule 86B"},
                headers={"Authorization": f"Bearer {token}"},
            )
            assert authed.status_code == 200
            assert authed.json()["tenant_id"] == "firm_mehta_tax"
            assert mock_searcher.search.call_args.kwargs["tenant_id"] == "firm_mehta_tax"
        finally:
            if orig_auth_req is not None:
                get_settings().auth_required = orig_auth_req
            state.searcher = orig_searcher
