"""Unit tests for B2B GST Contract Auditor, .docx parsing, and MS Word Office.js Add-in."""

from __future__ import annotations

import xml.etree.ElementTree as ET
from io import BytesIO
from unittest.mock import AsyncMock, patch

from docx import Document
from fastapi.testclient import TestClient

from gst_copilot.api.main import app
from gst_copilot.auth.tenant import create_access_token
from gst_copilot.contracts.auditor import (
    audit_contract_structure,
    extract_text_from_contract_bytes,
)
from gst_copilot.retrieval.search import RetrievedClause


def _build_docx_bytes(paragraphs: list[str], table_rows: list[list[str]] | None = None) -> bytes:
    doc = Document()
    for p in paragraphs:
        doc.add_paragraph(p)
    if table_rows:
        tbl = doc.add_table(rows=len(table_rows), cols=len(table_rows[0]))
        for r_idx, row in enumerate(table_rows):
            for c_idx, val in enumerate(row):
                tbl.rows[r_idx].cells[c_idx].text = val
    buf = BytesIO()
    doc.save(buf)
    return buf.getvalue()


def test_contract_auditor_flags_high_risk_clauses_and_all_inclusive_pricing() -> None:
    risky_msa = (
        "Master Services Agreement for custom software and multi-branch pan-India GTA freight "
        "services for an all-inclusive fee of Rs. 25,00,000. Any disputes shall be resolved "
        "through arbitration."
    )
    meta = audit_contract_structure(risky_msa)
    by_code = {f.code: f for f in meta.findings}
    assert meta.risk_score == 100
    assert by_code["ITC_INDEMNITY_16_2_AA"].severity == "high"
    assert by_code["HSN_SAC_RATE_CLARITY"].severity == "high"
    assert by_code["RCM_LIABILITY_ALLOCATION"].severity == "high"
    assert by_code["STAMP_DUTY_AND_ARBITRATION_SEAT"].severity == "high"
    assert by_code["EINVOICE_IRN_RULE_48_4"].severity == "medium"
    assert by_code["ISD_SECTION_20_MANDATE"].severity == "medium"


def test_contract_auditor_passes_compliant_contract_low_risk() -> None:
    clean_msa = (
        "IT Services Agreement specifying SAC 998314 exclusive of GST. Supplier commits to "
        "GSTR-1 and GSTR-2B reflection under Section 16(2)(aa) with full ITC indemnity and "
        "valid Rule 48(4) IRN QR code e-invoice. Any GTA services attract Reverse Charge (RCM). "
        "Seat of arbitration shall be Mumbai, India, executed on proper State stamp duty."
    )
    meta = audit_contract_structure(clean_msa)
    assert meta.risk_score == 0
    assert all(f.severity == "ok" for f in meta.findings)


def test_extract_text_from_contract_bytes_reads_docx_and_tables() -> None:
    raw = _build_docx_bytes(
        ["Vendor Agreement Clause 1: SAC 998314 applies."],
        table_rows=[["Service", "Rate"], ["IT Support", "18%"]],
    )
    extracted = extract_text_from_contract_bytes(raw, "vendor_msa.docx")
    assert "SAC 998314 applies." in extracted
    assert "IT Support | 18%" in extracted


def test_contracts_audit_and_word_addin_endpoints() -> None:
    raw_docx = _build_docx_bytes(
        [
            "Vendor Agreement with Apex Tech (GSTIN: 27AABCU9603R1ZM, phone +91 9876543210). "
            "Covers GTA freight transport for an all-inclusive fee."
        ]
    )
    sample_clause = RetrievedClause(
        chunk_id="cgst_igst_2024_05_v1_CGST_SEC_16_0001",
        doc_id="cgst_igst_2024_05",
        doc_type="cgst_act",
        citation_key="CGST_SEC_16",
        section_or_rule="Section 16(2)(aa)",
        parent_heading="Chapter V",
        effective_from=20220101,
        effective_to=99991231,
        page_no=54,
        bboxes=[],
        text=(
            "the details of the invoice or debit note referred to in clause (a) has been "
            "furnished by the supplier in the statement of outward supplies"
        ),
        rrf_score=1.0,
        rerank_score=0.0,
    )
    token = create_access_token("firm_sharma_ca")
    headers = {"Authorization": f"Bearer {token}"}

    with TestClient(app) as client:
        pane = client.get("/word-addin/taskpane.html")
        assert pane.status_code == 200
        assert "office.js" in pane.text
        assert "Word.run" in pane.text

        manifest = client.get("/word-addin/manifest.xml")
        assert manifest.status_code == 200
        root = ET.fromstring(manifest.text)
        assert root.tag.endswith("OfficeApp")
        ns = {"o": "http://schemas.microsoft.com/office/appforoffice/1.1"}
        assert root.find("o:IconUrl", ns) is not None
        assert root.find("o:HighResolutionIconUrl", ns) is not None

        icon32 = client.get("/word-addin/icon-32.png")
        icon64 = client.get("/word-addin/icon-64.png")
        assert icon32.status_code == 200 and icon32.headers["content-type"] == "image/png"
        assert icon64.status_code == 200 and icon64.headers["content-type"] == "image/png"

        with patch(
            "gst_copilot.api.main.retrieve_contract_authorities",
            new=AsyncMock(return_value=([sample_clause], {"retrieval_total_ms": 12.5})),
        ):
            res = client.post(
                "/contracts/audit",
                files={
                    "file": (
                        "vendor_msa.docx",
                        raw_docx,
                        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                    )
                },
                data={"use_llm": "false"},
                headers=headers,
            )

        assert res.status_code == 200
        body = res.json()
        assert body["tenant_id"] == "firm_sharma_ca"
        assert body["model_used"] == "deterministic_audit"
        assert body["redaction"]["total_redacted"] >= 2
        assert body["metadata"]["risk_score"] > 0
        assert len(body["clauses"]) == 1
