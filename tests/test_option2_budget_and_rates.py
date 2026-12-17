"""Option 2 unit tests for daily LLM credit guardrail, GST rate tables, and E2E scoring."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import AsyncMock, patch

import pymupdf

from gst_copilot.evals.e2e_runner import summarize_e2e_results
from gst_copilot.ingestion.gst_rates_pack import (
    CORE_RATE_AND_RCM_SPECS,
    extract_rate_rows_from_pdf,
)
from gst_copilot.llm.client import GeminiSynthesisClient
from gst_copilot.retrieval.search import RetrievedClause


def _sample_clause() -> RetrievedClause:
    return RetrievedClause(
        chunk_id="notif_13_2017_ctr_rcm_legal_v1_GST_RCM_LEGAL_0001",
        doc_id="notif_13_2017_ctr_rcm_legal",
        doc_type="notification_ctr",
        citation_key="GST_RCM_LEGAL",
        section_or_rule="Notif. 13/2017-CT(R) Sl. No. 2 (SAC 9982)",
        parent_heading="CGST RCM",
        effective_from=20170701,
        effective_to=99991231,
        page_no=1,
        bboxes=[],
        text=(
            "Services supplied by an individual advocate or firm of advocates to any business "
            "entity attract 18% GST under Reverse Charge Mechanism (RCM)."
        ),
        rrf_score=0.04,
        rerank_score=0.04,
    )


async def test_daily_llm_budget_guard_blocks_vertex_calls_above_cap(tmp_path: Path) -> None:
    sa = tmp_path / "sa.json"
    sa.write_text('{"project_id": "test-proj"}', encoding="utf-8")

    client = GeminiSynthesisClient(redis_client=None)
    orig_cap = client.settings.max_llm_calls_per_day
    orig_creds = client.settings.gcp_credentials_json
    try:
        client.settings.max_llm_calls_per_day = 1
        client.settings.gcp_credentials_json = sa
        clause = _sample_clause()

        fake_vertex_out = {
            "summary": "Legal services attract 18% RCM.",
            "insufficient_source": False,
            "claims": [
                {
                    "statement": "18% RCM applies.",
                    "chunk_id": clause.chunk_id,
                    "citation_label": "Sl. No. 2",
                    "effective_date": "2017-07-01",
                    "verbatim_quote": "attract 18% GST under Reverse Charge Mechanism (RCM).",
                }
            ],
        }
        with patch.object(
            client, "_call_vertex_gemini", new=AsyncMock(return_value=fake_vertex_out)
        ) as vertex_mock:
            first = await client.synthesize_and_verify("RCM on advocate fees?", [clause])
            assert first.model_used == "vertex:asia-south1/gemini-2.5-flash"
            assert vertex_mock.await_count == 1

            # Second uncached call exceeds MAX_LLM_CALLS_PER_DAY=1 -> offline guard kicks in
            second = await client.synthesize_and_verify("RCM on advocate fees 2?", [clause])
            assert second.model_used == "extractive_budget_guard"
            assert "Daily Vertex Budget Cap Reached" in second.answer.summary
            assert vertex_mock.await_count == 1
    finally:
        client.settings.max_llm_calls_per_day = orig_cap
        client.settings.gcp_credentials_json = orig_creds
        await client.close()


def test_core_rate_pack_specs_and_pdfplumber_extractor(tmp_path: Path) -> None:
    keys = {s.target_citation_key for s in CORE_RATE_AND_RCM_SPECS}
    assert {
        "GST_SAC_998314",
        "GST_SAC_9954",
        "GST_SAC_9963",
        "GST_RCM_GTA",
        "GST_RCM_LEGAL",
        "GST_RCM_RESIDENTIAL",
    }.issubset(keys)

    # Create a quick PDF with a bordered table so pdfplumber extracts structured cells
    doc = pymupdf.open()
    page = doc.new_page()
    page.draw_rect(pymupdf.Rect(50, 50, 500, 110))
    page.draw_line(pymupdf.Point(50, 80), pymupdf.Point(500, 80))
    page.draw_line(pymupdf.Point(160, 50), pymupdf.Point(160, 110))
    page.draw_line(pymupdf.Point(390, 50), pymupdf.Point(390, 110))
    page.insert_text((60, 70), "SAC Code", fontsize=10)
    page.insert_text((170, 70), "Description", fontsize=10)
    page.insert_text((400, 70), "GST Rate", fontsize=10)
    page.insert_text((60, 100), "998314", fontsize=10)
    page.insert_text((170, 100), "IT Software Services", fontsize=10)
    page.insert_text((400, 100), "18%", fontsize=10)
    pdf_path = tmp_path / "rate_table.pdf"
    doc.save(pdf_path)
    doc.close()

    rows = extract_rate_rows_from_pdf(pdf_path)
    assert any("998314" in r and "18%" in r for r in rows)


def test_e2e_summary_computes_grounding_and_refusal_rates() -> None:
    sample = [
        {
            "id": "e1",
            "scope": "in_scope",
            "insufficient_source": False,
            "verified_claims": 3,
            "grounded_ratio": 1.0,
            "citation_hit": True,
            "total_ms": 1200.0,
        },
        {
            "id": "e2",
            "scope": "out_of_scope",
            "insufficient_source": True,
            "verified_claims": 0,
            "grounded_ratio": 0.0,
            "citation_hit": True,
            "total_ms": 900.0,
        },
    ]
    summary = summarize_e2e_results(sample)
    assert summary["in_scope_grounded_rate"] == 1.0
    assert summary["out_of_scope_refusal_rate"] == 1.0
    assert summary["mean_grounded_ratio"] == 1.0
