"""Stage 2 unit tests for quote verification, Vertex JSON auth, amendments, and /ask."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

from fastapi.testclient import TestClient

from gst_copilot.api.main import app, state
from gst_copilot.ingestion.amendment_extractor import (
    extract_amendments_for_provision,
    extract_amendments_from_text,
)
from gst_copilot.llm.client import GeminiSynthesisClient, _extractive_fallback
from gst_copilot.llm.verifier import ClaimDraft, verify_claims_against_clauses
from gst_copilot.retrieval.search import ParsedGSTQuery, RetrievedClause, SearchResponse


def _sample_clause() -> RetrievedClause:
    return RetrievedClause(
        chunk_id="cgst_igst_2024_05_v1_CGST_RULE_86B_001",
        doc_id="cgst_igst_2024_05",
        doc_type="cgst_rule",
        citation_key="CGST_RULE_86B",
        section_or_rule=(
            "Rule 86B: Restrictions on use of amount available in electronic credit ledger"
        ),
        parent_heading="CHAPTER X",
        effective_from=20210101,
        effective_to=99991231,
        page_no=230,
        bboxes=[{"page_no": 230, "nx0": 0.1, "ny0": 0.2, "nx1": 0.8, "ny1": 0.4}],
        text=(
            "Rule 86B. Restrictions on use of amount available in electronic credit ledger.-\n"
            "Notwithstanding anything contained in these rules, the registered person shall not "
            "use the amount available in electronic credit ledger to discharge his liability "
            "towards output tax in excess of ninety-nine per cent. of such tax liability."
        ),
        rrf_score=0.032,
        rerank_score=8.29,
    )


def test_verifier_accepts_grounded_quote_and_attaches_bboxes() -> None:
    clause = _sample_clause()
    draft = ClaimDraft(
        statement="ITC cannot be used to pay more than 99% of output tax liability.",
        chunk_id=clause.chunk_id,
        citation_label="Rule 86B",
        effective_date="2021-01-01",
        verbatim_quote=(
            "shall not use the amount available in electronic credit ledger to discharge his "
            "liability towards output tax in excess of ninety-nine per cent."
        ),
    )

    verified = verify_claims_against_clauses("Rule 86B caps ITC usage at 99%.", [draft], [clause])
    assert not verified.insufficient_source
    assert verified.grounded_ratio == 1.0
    assert verified.rejected_count == 0
    assert verified.claims[0].page_no == 230
    assert verified.claims[0].bboxes == clause.bboxes


def test_verifier_rejects_hallucinated_chunk_and_fabricated_quote() -> None:
    clause = _sample_clause()
    bad_chunk = ClaimDraft(
        statement="Fake chunk",
        chunk_id="nonexistent_chunk_id",
        citation_label="Rule 999",
        effective_date="2024-01-01",
        verbatim_quote="totally fabricated quote text here",
    )
    bad_quote = ClaimDraft(
        statement="Made up 50% rule",
        chunk_id=clause.chunk_id,
        citation_label="Rule 86B",
        effective_date="2021-01-01",
        verbatim_quote="registered person may discharge only fifty percent using cash ledger",
    )

    verified = verify_claims_against_clauses(
        "Unverified answer.", [bad_chunk, bad_quote], [clause]
    )
    assert verified.insufficient_source is True
    assert verified.grounded_ratio == 0.0
    assert verified.rejected_count == 2
    assert verified.claims == []


def test_extractive_fallback_produces_verifiable_claim() -> None:
    clause = _sample_clause()
    summary, drafts = _extractive_fallback([clause])
    assert "Offline Extractive Mode" in summary
    verified = verify_claims_against_clauses(summary, drafts, [clause])
    assert not verified.insufficient_source
    assert len(verified.claims) == 1


def test_amendment_extractor_parses_cbic_footnotes() -> None:
    text = (
        "1 Substituted (w.e.f. 01.10.2022) vide Notification No. 19/2022- CT dated 28.09.2022.\n"
        "2 Inserted (w.e.f. 01.01.2021) vide Notification No. 94/2020-CT dated 22.12.2020."
    )
    edges = extract_amendments_from_text("CGST_RULE_86B", text)
    assert len(edges) == 2
    assert edges[0].source_doc_id == "notif_19_2022_ct"
    assert edges[0].relation == "amends"
    assert edges[0].effective_date == date(2022, 10, 1)
    assert edges[1].source_doc_id == "notif_94_2020_ct"
    assert edges[1].relation == "inserts"
    assert edges[1].effective_date == date(2021, 1, 1)


def test_amendment_extractor_parses_wrapped_notification_number() -> None:
    text = (
        "2 Inserted vide The Finance Act, 2023 dated 31.03.2023, notified through "
        "Notification No.\n28/2023 – CT dated 31.07.2023 - w.e.f. 01.10.2023."
    )
    edges = extract_amendments_from_text("CGST_SEC_122", text)
    assert len(edges) == 1
    assert edges[0].source_doc_id == "notif_28_2023_ct"
    assert edges[0].relation == "inserts"
    assert edges[0].effective_date == date(2023, 7, 31)


def test_amendment_extractor_ignores_standalone_omitted_heading() -> None:
    text = (
        "OMITTED\n"
        "1. Omitted (w.e.f. 01.07.2019) by Notification No. 14/2022 - CT dated 05.07.2022"
    )
    edges = extract_amendments_from_text("CGST_RULE_95", text)
    assert len(edges) == 1
    assert edges[0].source_doc_id == "notif_14_2022_ct"
    assert edges[0].relation == "omits"
    assert edges[0].effective_date == date(2019, 7, 1)


def test_amendment_extractor_reads_separated_footnotes() -> None:
    clause_text = "Rule 86B. Restrictions on use of amount available in electronic credit ledger."
    footnotes = (
        "1 Substituted (w.e.f. 01.10.2022) vide Notification No. 19/2022- CT dated 28.09.2022."
    )
    edges = extract_amendments_for_provision("CGST_RULE_86B", clause_text, footnotes)
    assert len(edges) == 1
    assert edges[0].source_doc_id == "notif_19_2022_ct"
    assert edges[0].effective_date == date(2022, 10, 1)
    assert extract_amendments_for_provision("CGST_RULE_86B", clause_text) == []


async def test_ask_and_stream_endpoints_with_mocked_retrieval() -> None:
    clause = _sample_clause()
    mock_res = SearchResponse(
        query="Rule 86B limit?",
        parsed=ParsedGSTQuery(raw_query="Rule 86B limit?", citation_keys=["CGST_RULE_86B"]),
        cache_hit=False,
        latency_ms={"router_ms": 0.02, "total_ms": 25.0},
        clauses=[clause],
    )

    with TestClient(app) as client:
        orig_searcher = state.searcher
        orig_synth = state.synthesizer
        try:
            mock_searcher = AsyncMock()
            mock_searcher.search = AsyncMock(return_value=mock_res)
            state.searcher = mock_searcher
            state.synthesizer = GeminiSynthesisClient(redis_client=None)

            with patch.object(
                state.synthesizer, "_resolve_auth_config", return_value=(None, "")
            ):
                res = client.post("/ask", json={"query": "Rule 86B limit?", "top_k": 3})
                assert res.status_code == 200
                body = res.json()
                assert body["model_used"] == "extractive_offline"
                assert len(body["answer"]["claims"]) == 1
                assert body["answer"]["claims"][0]["verified"] is True

                stream_res = client.post(
                    "/ask/stream", json={"query": "Rule 86B limit?", "top_k": 3}
                )
                assert stream_res.status_code == 200
                assert "event: sources" in stream_res.text
                assert "event: answer" in stream_res.text
        finally:
            if state.synthesizer is not None:
                await state.synthesizer.close()
            state.searcher = orig_searcher
            state.synthesizer = orig_synth


async def test_vertex_gemini_service_account_json_auth(tmp_path: Path) -> None:
    sa_file = tmp_path / "project-sa.json"
    sa_file.write_text(
        json.dumps({"type": "service_account", "project_id": "gst-prod-mumbai-123"}),
        encoding="utf-8",
    )
    clause = _sample_clause()
    client = GeminiSynthesisClient(redis_client=None)

    fake_creds = MagicMock()
    fake_creds.valid = True
    fake_creds.token = "ya29.fake-vertex-token"

    fake_resp = MagicMock()
    fake_resp.status_code = 200
    fake_resp.raise_for_status = MagicMock()
    fake_resp.json.return_value = {
        "candidates": [
            {
                "content": {
                    "parts": [
                        {
                            "text": json.dumps(
                                {
                                    "summary": "Rule 86B caps ITC offset at 99%.",
                                    "insufficient_source": False,
                                    "claims": [
                                        {
                                            "statement": "ITC offset capped at 99%.",
                                            "chunk_id": clause.chunk_id,
                                            "citation_label": "Rule 86B",
                                            "effective_date": "2021-01-01",
                                            "verbatim_quote": (
                                                "discharge his liability towards output tax "
                                                "in excess of ninety-nine per cent."
                                            ),
                                        }
                                    ],
                                }
                            )
                        }
                    ]
                }
            }
        ]
    }

    try:
        with (
            patch.object(
                client, "_resolve_auth_config", return_value=(sa_file, "gst-prod-mumbai-123")
            ),
            patch(
                "gst_copilot.llm.client.service_account.Credentials.from_service_account_file",
                return_value=fake_creds,
            ),
            patch.object(client.http, "post", new=AsyncMock(return_value=fake_resp)) as post_mock,
        ):
            synth = await client.synthesize_and_verify("Rule 86B?", [clause])
            assert synth.model_used == "vertex:asia-south1/gemini-2.5-flash"
            assert not synth.answer.insufficient_source
            assert synth.answer.claims[0].verified is True
            called_url = post_mock.call_args.args[0]
            assert "asia-south1-aiplatform.googleapis.com" in called_url
            assert "projects/gst-prod-mumbai-123/" in called_url
            assert post_mock.call_args.kwargs["headers"]["Authorization"] == (
                "Bearer ya29.fake-vertex-token"
            )
    finally:
        await client.close()
