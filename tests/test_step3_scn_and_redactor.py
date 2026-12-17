"""Step 3 unit tests for DPDP PII redaction, SCN notice parser, and /scn/analyze."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pymupdf
from fastapi.testclient import TestClient

from gst_copilot.api.main import app, state
from gst_copilot.llm.client import GeminiSynthesisClient
from gst_copilot.notices.analyzer import extract_text_from_pdf_bytes, parse_notice_metadata
from gst_copilot.privacy.redactor import redact_pii
from gst_copilot.retrieval.search import ParsedGSTQuery, RetrievedClause, SearchResponse


def _sample_sec16_clause() -> RetrievedClause:
    return RetrievedClause(
        chunk_id="notif_17_2024_ct_s16_5_v2_CGST_SEC_16_0001",
        doc_id="notif_17_2024_ct_s16_5",
        doc_type="notification_ct",
        citation_key="CGST_SEC_16",
        section_or_rule="Section 16(5): Extended ITC time limit for FY 2017-18 to 2020-21",
        parent_heading="Finance (No. 2) Act, 2024",
        effective_from=20240927,
        effective_to=99991231,
        page_no=1,
        bboxes=[],
        text=(
            "Section 16(5): Notwithstanding anything contained in sub-section (4), in respect of "
            "an invoice pertaining to Financial Years 2017-18, 2018-19, 2019-20 and 2020-21, "
            "the registered person shall be entitled to take input tax credit in any return under "
            "section 39 filed up to the thirtieth day of November, 2021."
        ),
        rrf_score=0.04,
        rerank_score=0.04,
    )


def test_dpdp_redactor_masks_gstin_pan_email_phone_din_and_name() -> None:
    raw = (
        "FORM GST DRC-01 DIN: CBIC2025011512345678\n"
        "To: M/s Bharat Precision Gears Pvt Ltd\n"
        "GSTIN: 27AABCU9603R1ZM, PAN: AABCU9603R\n"
        "Contact: finance@bharatgears.in, +91 9876543210\n"
        "Notice under Section 73 for FY 2019-20."
    )
    res = redact_pii(raw)
    assert "27AABCU9603R1ZM" not in res.redacted_text
    assert "AABCU9603R" not in res.redacted_text
    assert "finance@bharatgears.in" not in res.redacted_text
    assert "9876543210" not in res.redacted_text
    assert "CBIC2025011512345678" not in res.redacted_text
    assert "Bharat Precision Gears Pvt Ltd" not in res.redacted_text
    assert "[GSTIN_1]" in res.redacted_text
    assert "[PAN_1]" in res.redacted_text
    assert "[EMAIL_1]" in res.redacted_text
    assert "[PHONE_1]" in res.redacted_text
    assert "[DIN_1]" in res.redacted_text
    assert "[TAXPAYER_1]" in res.redacted_text
    assert "Section 73" in res.redacted_text
    assert "FY 2019-20" in res.redacted_text


def test_notice_parser_triggers_amnesty_section16_5_and_limitation_checks() -> None:
    text = (
        "FORM GST DRC-01 Show Cause Notice dated 15-01-2025 under Section 73 read with "
        "Section 16(4) for FY 2019-20. Total Demand: Rs. 14,50,000."
    )
    meta = parse_notice_metadata(text)
    assert meta.form_type == "DRC-01"
    assert meta.financial_year == "2019-20"
    assert meta.as_of_date_int == 20200331
    assert meta.issue_date == "2025-01-15"
    assert "CGST_SEC_73" in meta.invoked_citations
    assert "CGST_SEC_16" in meta.invoked_citations
    assert "14,50,000" in meta.demanded_amounts

    codes = {c.code for c in meta.statutory_checks}
    assert "SEC_128A_AMNESTY" in codes
    assert "SEC_16_5_RETROSPECTIVE" in codes
    assert "SEC_73_LIMITATION_CHECK" in codes


def test_notice_parser_flags_wrong_fy_for_section_74a() -> None:
    meta = parse_notice_metadata("Notice under Section 74A for FY 2022-23 dated 10-12-2024.")
    codes = {c.code for c in meta.statutory_checks}
    assert "SEC_74A_WRONG_FY" in codes


def test_extract_text_from_pdf_bytes() -> None:
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text((72, 72), "FORM GST ASMT-10 Scrutiny Notice for FY 2021-22", fontsize=11)
    pdf_bytes = doc.tobytes()
    doc.close()

    extracted = extract_text_from_pdf_bytes(pdf_bytes)
    assert "ASMT-10" in extracted
    assert "FY 2021-22" in extracted


async def test_scn_analyze_endpoint_redacts_pii_before_llm() -> None:
    clause = _sample_sec16_clause()
    mock_res = SearchResponse(
        query="Section 16",
        parsed=ParsedGSTQuery(raw_query="Section 16", citation_keys=["CGST_SEC_16"]),
        cache_hit=False,
        latency_ms={"router_ms": 0.02, "total_ms": 15.0},
        clauses=[clause],
    )

    with TestClient(app) as client:
        orig_searcher = state.searcher
        orig_synth = state.synthesizer
        try:
            mock_searcher = MagicMock()
            mock_searcher.search = AsyncMock(return_value=mock_res)
            state.searcher = mock_searcher

            synth = GeminiSynthesisClient(redis_client=None)
            state.synthesizer = synth

            with patch.object(synth, "_resolve_auth_config", return_value=(None, "")):
                res = client.post(
                    "/scn/analyze",
                    data={
                        "notice_text": (
                            "FORM GST DRC-01 dated 15-01-2025. GSTIN: 27AABCU9603R1ZM. "
                            "Notice under Section 73 and Section 16(4) for FY 2019-20. "
                            "Total Demand: Rs. 8,25,000."
                        )
                    },
                )
            assert res.status_code == 200
            body = res.json()
            assert body["redaction"]["total_redacted"] >= 1
            assert "27AABCU9603R1ZM" not in body["redaction"]["redacted_preview"]
            assert body["metadata"]["form_type"] == "DRC-01"
            assert body["metadata"]["financial_year"] == "2019-20"
            assert len(body["answer"]["claims"]) == 1
        finally:
            if state.synthesizer is not None:
                await state.synthesizer.close()
            state.searcher = orig_searcher
            state.synthesizer = orig_synth
