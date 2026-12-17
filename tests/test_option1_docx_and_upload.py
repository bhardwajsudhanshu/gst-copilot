"""Option 1 unit tests for .docx SCN reply export and tenant-isolated PDF uploads."""

from __future__ import annotations

from io import BytesIO
from pathlib import Path
from unittest.mock import AsyncMock, patch

import pymupdf
from docx import Document
from fastapi.testclient import TestClient

from gst_copilot.api.main import app
from gst_copilot.auth.tenant import create_access_token
from gst_copilot.notices.docx_exporter import build_scn_reply_docx


def _sample_scn_payload() -> dict:
    return {
        "tenant_id": "firm_sharma_ca",
        "redaction": {"total_redacted": 4, "counts": {"GSTIN": 1, "PAN": 1}},
        "metadata": {
            "form_type": "DRC-01",
            "financial_year": "2019-20",
            "issue_date": "2025-01-15",
            "invoked_citations": ["CGST_SEC_73", "CGST_SEC_16"],
            "demanded_amounts": ["14,50,000"],
            "statutory_checks": [
                {
                    "code": "SEC_128A_AMNESTY",
                    "title": "Section 128A Conditional Interest & Penalty Waiver",
                    "severity": "relief",
                    "citation_key": "CGST_SEC_128A",
                    "explanation": "Eligible for Section 128A amnesty waiver.",
                }
            ],
        },
        "answer": {
            "summary": "The notice for FY 2019-20 is covered by Section 16(5) and Section 128A.",
            "claims": [
                {
                    "statement": "Section 73 requires timely issuance of notice.",
                    "citation_label": "Section 73",
                    "page_no": 324,
                    "verbatim_quote": "proper officer shall serve notice",
                    "match_score": 1.0,
                }
            ],
        },
    }


def test_build_scn_reply_docx_contains_sections_and_claims() -> None:
    docx_bytes = build_scn_reply_docx(_sample_scn_payload())
    doc = Document(BytesIO(docx_bytes))
    full_text = "\n".join(p.text for p in doc.paragraphs)
    assert "DRAFT REPLY TO DRC-01" in full_text
    assert "SEC_128A_AMNESTY" in full_text
    assert "Section 16(5)" in full_text
    assert len(doc.tables) == 2
    assert "proper officer shall serve notice" in doc.tables[1].rows[1].cells[2].text


def test_export_scn_docx_endpoint_returns_word_attachment() -> None:
    token = create_access_token("firm_sharma_ca")
    with TestClient(app) as client:
        res = client.post(
            "/scn/export-docx",
            json=_sample_scn_payload(),
            headers={"Authorization": f"Bearer {token}"},
        )
        assert res.status_code == 200
        assert "wordprocessingml.document" in res.headers["content-type"]
        assert "GST_Reply_DRC-01_2019-20.docx" in res.headers["content-disposition"]
        doc = Document(BytesIO(res.content))
        assert len(doc.tables) == 2


def test_upload_tenant_document_saves_under_tenant_and_calls_ingest(tmp_path: Path) -> None:
    pdf_doc = pymupdf.open()
    page = pdf_doc.new_page()
    page.insert_text((72, 72), "Firm Sharma CA Internal GST Playbook on Rule 86B", fontsize=11)
    pdf_bytes = pdf_doc.tobytes()
    pdf_doc.close()

    token = create_access_token("firm_sharma_ca")
    with TestClient(app) as client:
        from gst_copilot.config import get_settings

        settings = get_settings()
        orig_raw_dir = settings.raw_pdf_dir
        try:
            settings.raw_pdf_dir = tmp_path
            with patch(
                "gst_copilot.api.main.ingest_pdf", new=AsyncMock(return_value=1)
            ) as ingest_mock:
                res = client.post(
                    "/documents/upload",
                    files={"file": ("sharma_memo.pdf", pdf_bytes, "application/pdf")},
                    data={"title": "Sharma Internal Memo", "effective_from": "2026-01-01"},
                    headers={"Authorization": f"Bearer {token}"},
                )
            assert res.status_code == 200
            body = res.json()
            assert body["tenant_id"] == "firm_sharma_ca"
            assert body["chunks_indexed"] == 1
            assert ingest_mock.call_args.kwargs["tenant_id"] == "firm_sharma_ca"
            assert Path(body["stored_path"]).exists()
        finally:
            settings.raw_pdf_dir = orig_raw_dir
