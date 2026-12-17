"""Generate department/court-ready .docx draft replies from verified SCN analysis payloads."""

from __future__ import annotations

from io import BytesIO
from typing import Any

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Pt


def build_scn_reply_docx(payload: dict[str, Any]) -> bytes:
    """Render a structured, citation-locked GST Show Cause Notice reply as a .docx file."""
    meta = payload.get("metadata", {})
    redaction = payload.get("redaction", {})
    answer = payload.get("answer", {})
    tenant_id = str(payload.get("tenant_id", "public"))

    form_type = str(meta.get("form_type", "GST NOTICE"))
    fy = str(meta.get("financial_year") or "N/A")
    issue_date = str(meta.get("issue_date") or "N/A")
    invoked = ", ".join(meta.get("invoked_citations") or []) or "General"
    demands = ", ".join(meta.get("demanded_amounts") or []) or "As per Notice"

    doc = Document()

    style = doc.styles["Normal"]
    style.font.name = "Calibri"
    style.font.size = Pt(10.5)

    heading = doc.add_heading(f"DRAFT REPLY TO {form_type}", level=1)
    heading.alignment = WD_ALIGN_PARAGRAPH.CENTER

    sub = doc.add_paragraph(
        f"Before the Proper Officer (Goods & Services Tax) | Workspace: {tenant_id}"
    )
    sub.alignment = WD_ALIGN_PARAGRAPH.CENTER

    # Notice Reference Summary Table
    ref_table = doc.add_table(rows=5, cols=2)
    ref_table.style = "Table Grid"
    ref_rows = [
        ("Notice / Form Type", form_type),
        ("Financial Year", fy),
        ("Notice Issue Date", issue_date),
        ("Invoked Provisions", invoked),
        (
            "Demanded Amount(s) / PII Status",
            f"INR {demands} (DPDP Masked: {redaction.get('total_redacted', 0)} items)",
        ),
    ]
    for idx, (label, val) in enumerate(ref_rows):
        row_cells = ref_table.rows[idx].cells
        row_cells[0].text = label
        row_cells[1].text = val

    # Section 1: Preliminary Statutory & Limitation Checks
    doc.add_heading("1. Preliminary Objections & Statutory Checks", level=2)
    checks = meta.get("statutory_checks") or []
    if not checks:
        doc.add_paragraph("No automated limitation or amnesty flags triggered.")
    else:
        for chk in checks:
            p = doc.add_paragraph(style="List Bullet")
            run_title = p.add_run(
                f"[{chk.get('code', 'CHECK')}] {chk.get('title', '')} "
                f"({chk.get('citation_key', '')}): "
            )
            run_title.bold = True
            p.add_run(str(chk.get("explanation", "")))

    # Section 2: Legal Submissions & Draft Reply
    doc.add_heading("2. Submissions on Law & Merits", level=2)
    doc.add_paragraph(str(answer.get("summary", "")))

    # Section 3: Verified Statutory Authorities & Verbatim Extracts
    doc.add_heading("3. Verified Statutory Authorities Cited", level=2)
    claims = answer.get("claims") or []
    if not claims:
        doc.add_paragraph("No verified claims attached.")
    else:
        auth_table = doc.add_table(rows=1, cols=4)
        auth_table.style = "Table Grid"
        hdr = auth_table.rows[0].cells
        hdr[0].text = "Citation & Page"
        hdr[1].text = "Submission Point"
        hdr[2].text = "Verbatim Statutory Extract"
        hdr[3].text = "Match"

        for cl in claims:
            row = auth_table.add_row().cells
            row[0].text = f"{cl.get('citation_label', '')}\n(p.{cl.get('page_no', '-')})"
            row[1].text = str(cl.get("statement", ""))
            row[2].text = f"\"{cl.get('verbatim_quote', '')}\""
            score = cl.get("match_score", 0.0)
            row[3].text = f"{round(float(score) * 100)}%"

    doc.add_heading("4. Prayer", level=2)
    doc.add_paragraph(
        "In view of the statutory provisions, limitation rules, and CBIC clarifications "
        "cited above, it is respectfully prayed that the present proceedings initiated vide "
        f"{form_type} for FY {fy} be dropped and an opportunity of personal hearing be granted "
        "prior to passing any adverse order."
    )

    disclaimer = doc.add_paragraph()
    disc_run = disclaimer.add_run(
        "Disclaimer: Draft prepared by GST Compliance Copilot for professional review by a "
        "Chartered Accountant / Advocate. Replace DPDP redaction placeholders ([GSTIN_1], "
        "[TAXPAYER_1]) and verify official CBIC notifications before filing."
    )
    disc_run.italic = True
    disc_run.font.size = Pt(9)

    buf = BytesIO()
    doc.save(buf)
    return buf.getvalue()
