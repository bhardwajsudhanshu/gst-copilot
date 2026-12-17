"""Step 2 unit tests for post-2024 bitemporal amendments, explicit as_of_date, and specs."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

from fastapi.testclient import TestClient

from gst_copilot.api.main import app, state
from gst_copilot.ingestion.post_2024_pack import POST_MAY_2024_AMENDMENTS
from gst_copilot.retrieval.search import ParsedGSTQuery, SearchResponse


def test_post_2024_pack_specs_are_consistent_and_non_empty() -> None:
    keys = {spec.target_citation_key for spec in POST_MAY_2024_AMENDMENTS}
    assert {
        "CGST_SEC_16",
        "CGST_SEC_74A",
        "CGST_SEC_128A",
        "CGST_RULE_164",
        "CGST_RULE_47A",
        "CGST_SEC_20",
        "CGST_SEC_38",
        "CGST_RULE_67B",
        "CGST_RULE_142",
    }.issubset(keys)
    # Substituted sections must supersede older versions; additive insertions must not
    by_id = {s.new_doc_id: s for s in POST_MAY_2024_AMENDMENTS}
    assert by_id["notif_isd_2025_04_s20"].supersede_existing is True
    assert by_id["notif_16_2025_ct_s38"].supersede_existing is True
    assert by_id["notif_17_2024_ct_s16_5"].supersede_existing is False


def test_search_endpoint_passes_explicit_as_of_date() -> None:
    mock_res = SearchResponse(
        query="What does Section 20 say?",
        parsed=ParsedGSTQuery(
            raw_query="What does Section 20 say?",
            citation_keys=["CGST_SEC_20"],
            target_date_int=20240331,
        ),
        cache_hit=False,
        latency_ms={"router_ms": 0.02, "total_ms": 10.0},
        clauses=[],
    )

    with TestClient(app) as client:
        orig_searcher = state.searcher
        try:
            mock_searcher = MagicMock()
            mock_searcher.search = AsyncMock(return_value=mock_res)
            state.searcher = mock_searcher

            res = client.post(
                "/search",
                json={"query": "What does Section 20 say?", "top_k": 3, "as_of_date": "2024-03-31"},
            )
            assert res.status_code == 200
            assert mock_searcher.search.call_args.kwargs["as_of_date_int"] == 20240331

            bad = client.post(
                "/search",
                json={"query": "What does Section 20 say?", "as_of_date": "31-03-2024"},
            )
            assert bad.status_code == 422
        finally:
            state.searcher = orig_searcher


async def test_as_of_date_overrides_router_date() -> None:
    from gst_copilot.retrieval.search import GSTHybridSearcher

    searcher = GSTHybridSearcher(redis_client=None)
    try:
        with (
            patch("gst_copilot.retrieval.search.get_embedder") as emb_mock,
            patch.object(searcher.qdrant, "hybrid_search", new=AsyncMock(return_value=[])),
        ):
            emb = MagicMock()
            emb.embed_query.return_value = ([0.1], MagicMock(indices=[1], values=[1.0]))
            emb_mock.return_value = emb

            res = await searcher.search(
                "What does Section 20 say?",
                as_of_date_int=20240331,
            )
            assert res.parsed.target_date_int == 20240331
    finally:
        await searcher.close()
