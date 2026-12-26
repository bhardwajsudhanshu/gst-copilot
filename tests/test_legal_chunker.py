"""Unit tests for PyMuPDF chunking, bounding-box extraction, and deterministic routing."""

from __future__ import annotations

from pathlib import Path

import pymupdf

from gst_copilot.ingestion.legal_chunker import LegalPDFChunker
from gst_copilot.retrieval.search import parse_gst_query


def _create_synthetic_gst_pdf(path: Path) -> Path:
    """Generate a realistic synthetic GST PDF with Chapter, Sections, and Proviso."""
    doc = pymupdf.open()
    page = doc.new_page()
    lines = [
        "CHAPTER V - INPUT TAX CREDIT",
        "16. Eligibility and conditions for taking input tax credit.",
        "(1) Every registered person shall be entitled to take credit of input tax charged.",
        "(2) Notwithstanding anything contained in this section, no registered person shall",
        "be entitled to the credit of any input tax unless he is in possession of a tax invoice.",
        "Provided that where the goods against an invoice are received in lots or instalments,",
        "the registered person shall be entitled to take credit upon receipt of the last lot.",
        "17. Apportionment of credit and blocked credits.",
        "(5) Notwithstanding anything contained in sub-section (1), input tax credit shall not",
        "be available in respect of motor vehicles for transportation of persons.",
    ]
    y = 72
    for text in lines:
        page.insert_text((72, y), text, fontsize=10)
        y += 18
    doc.save(path)
    doc.close()
    return path


def test_legal_chunker_extracts_sections_and_bboxes(tmp_path: Path) -> None:
    pdf_path = _create_synthetic_gst_pdf(tmp_path / "cgst_sample.pdf")
    chunker = LegalPDFChunker(max_chunk_chars=1800)

    chunks = chunker.chunk_pdf(
        pdf_path=pdf_path,
        doc_id="cgst_act_sample",
        doc_type="cgst_act",
        act_or_rule="CGST Act 2017",
        version_num=1,
    )

    assert len(chunks) == 2
    assert chunks[0].citation_key == "CGST_SEC_16"
    assert chunks[0].parent_heading == "CHAPTER V - INPUT TAX CREDIT"
    assert "Provided that" in chunks[0].clause_text
    assert chunks[0].page_no == 1
    assert len(chunks[0].bboxes) == 1
    bbox = chunks[0].bboxes[0].to_dict()
    assert 0.0 < bbox["nx0"] < bbox["nx1"] < 1.0
    assert 0.0 < bbox["ny0"] < bbox["ny1"] < 1.0

    assert chunks[1].citation_key == "CGST_SEC_17"
    assert "motor vehicles" in chunks[1].clause_text


def test_legal_chunker_splits_oversized_section_on_proviso(tmp_path: Path) -> None:
    pdf_path = _create_synthetic_gst_pdf(tmp_path / "cgst_split.pdf")
    chunker = LegalPDFChunker(max_chunk_chars=240, min_chunk_chars=80)

    chunks = chunker.chunk_pdf(
        pdf_path=pdf_path,
        doc_id="cgst_act_split",
        doc_type="cgst_act",
        act_or_rule="CGST Act 2017",
    )

    sec16_chunks = [c for c in chunks if c.citation_key == "CGST_SEC_16"]
    assert len(sec16_chunks) >= 2
    assert all(c.bboxes for c in sec16_chunks)


def test_deterministic_query_parser_citations_and_fy() -> None:
    parsed = parse_gst_query(
        "Under Section 16(2)(aa) and Rule 86B, what was the ITC limit in FY 2021-22?"
    )
    assert parsed.citation_keys == ["CGST_SEC_16", "CGST_RULE_86B"]
    assert parsed.target_date_int == 20220331
    assert parsed.act_hint == "CGST"


def test_deterministic_query_parser_explicit_date_and_igst() -> None:
    parsed = parse_gst_query("IGST Section 13 place of supply as on 15-08-2023")
    assert parsed.citation_keys == ["IGST_SEC_13"]
    assert parsed.target_date_int == 20230815
    assert parsed.act_hint == "IGST"


def test_legal_chunker_separates_footnotes_from_clause_text(tmp_path: Path) -> None:
    doc = pymupdf.open()
    page = doc.new_page()
    body_lines = [
        "CHAPTER V - INPUT TAX CREDIT",
        "16. Eligibility and conditions for taking input tax credit.",
        "(1) Every registered person shall be entitled to take credit of input tax charged.",
        "Provided that the registered person shall furnish details of the invoice.",
    ]
    y = 72
    for text in body_lines:
        page.insert_text((72, y), text, fontsize=10)
        y += 18
    page.insert_text(
        (72, y),
        "1 Substituted (w.e.f. 01.10.2022) vide Notification No. 19/2022-CT dated 28.09.2022.",
        fontsize=8,
    )
    y += 14
    page.insert_text(
        (72, y),
        "read with Notification No. 20/2022-CT dated 28.09.2022.",
        fontsize=8,
    )
    pdf_path = tmp_path / "with_footnote.pdf"
    doc.save(pdf_path)
    doc.close()

    chunks = LegalPDFChunker().chunk_pdf(
        pdf_path=pdf_path,
        doc_id="cgst_act_footnote",
        doc_type="cgst_act",
        act_or_rule="CGST Act 2017",
    )

    assert len(chunks) == 1
    chunk = chunks[0]
    assert chunk.citation_key == "CGST_SEC_16"
    assert "Every registered person" in chunk.clause_text
    assert "Substituted" not in chunk.clause_text
    assert "Notification No. 19/2022" not in chunk.clause_text
    assert "Substituted (w.e.f. 01.10.2022)" in chunk.footnotes
    assert "read with Notification No. 20/2022-CT" in chunk.footnotes


def test_legal_chunker_keeps_list_lead_in_with_items(tmp_path: Path) -> None:
    doc = pymupdf.open()
    page = doc.new_page()
    lines = [
        "Rule 86B. Restrictions on use of amount available in electronic credit ledger.-",
        "(1) Notwithstanding anything contained in these rules, the registered person shall not",
        "use the amount available in electronic credit ledger to discharge his liability towards",
        "output tax in excess of ninety-nine per cent. of such tax liability, in cases where the",
        "value of taxable supply in a month exceeds fifty lakh rupees:",
        "Provided that the said restriction shall not apply where -",
        "(a) the said person or the proprietor or karta or the managing director or any of its",
        "two partners have suffered an aggregate turnover of up to two crore rupees;",
        "(b) the registered person availed of Input Tax Credit in respect of Input Service",
        "Distributor;",
    ]
    y = 72
    for text in lines:
        page.insert_text((72, y), text, fontsize=10)
        y += 18
    pdf_path = tmp_path / "rule_86b.pdf"
    doc.save(pdf_path)
    doc.close()

    chunks = LegalPDFChunker(max_chunk_chars=560).chunk_pdf(
        pdf_path=pdf_path,
        doc_id="cgst_rules_86b",
        doc_type="cgst_rule",
        act_or_rule="CGST Rules 2017",
    )

    assert len(chunks) == 2
    assert chunks[0].citation_key == "CGST_RULE_86B"
    assert chunks[0].clause_text.endswith("fifty lakh rupees:")
    assert chunks[1].clause_text.startswith("Provided that")
    assert "(a)" in chunks[1].clause_text
    assert "(b)" in chunks[1].clause_text


def test_legal_chunker_ignores_wrapped_lowercase_section_references(tmp_path: Path) -> None:
    doc = pymupdf.open()
    page = doc.new_page()
    lines = [
        "RULES",
        "Rule 37. Reversal of input tax credit in the case of non-payment of consideration.-",
        "(1) A registered person who fails to pay the supplier within 180 days under",
        "section 16.]",
    ]
    y = 72
    for text in lines:
        page.insert_text((72, y), text, fontsize=10)
        y += 18
    pdf_path = tmp_path / "wrapped_ref.pdf"
    doc.save(pdf_path)
    doc.close()

    chunks = LegalPDFChunker().chunk_pdf(
        pdf_path=pdf_path,
        doc_id="cgst_rules_wrapped",
        doc_type="cgst_rule",
        act_or_rule="CGST Rules 2017",
    )
    assert len(chunks) == 1
    assert chunks[0].citation_key == "CGST_RULE_37"
    assert "section 16.]" in chunks[0].clause_text


def test_legal_chunker_routes_historical_version_block_to_footnotes(tmp_path: Path) -> None:
    doc = pymupdf.open()
    page = doc.new_page()
    current_lines = [
        "Rule 138. Information to be furnished prior to commencement of movement of goods.",
        "(1) A registered person shall furnish information in Part A of FORM GST EWB-01.",
    ]
    y = 72
    for text in current_lines:
        page.insert_text((72, y), text, fontsize=10)
        y += 18

    page = doc.new_page()
    historical_lines = [
        "* Rule 138 was earlier substituted vide Notification No. 3/2018 dated 23.01.2018 w.e.f.",
        "01.02.2018. Before substitution, the version was::",
        "138. Information to be furnished prior to commencement of movement of goods and",
        "generation of e-way bill -",
        "(1) Every registered person who causes movement of goods of consignment value",
        "exceeding fifty thousand rupees shall furnish information in FORM GST EWB-01.",
    ]
    y = 72
    for text in historical_lines:
        page.insert_text((72, y), text, fontsize=10)
        y += 18

    page = doc.new_page()
    continuation_lines = [
        "** The version of substituted Rule is laid down below",
        '138. E-way rule-',
        '"Till such time an e-way bill system is developed and approved by the Council."',
        "Rule 138A. Documents and devices to be carried by a person-in-charge of a conveyance.",
        "(1) The person in charge of a conveyance shall carry a tax invoice.",
    ]
    y = 72
    for text in continuation_lines:
        page.insert_text((72, y), text, fontsize=10)
        y += 18

    pdf_path = tmp_path / "historical_rule_138.pdf"
    doc.save(pdf_path)
    doc.close()

    chunks = LegalPDFChunker().chunk_pdf(
        pdf_path=pdf_path,
        doc_id="cgst_history",
        doc_type="cgst_rule",
        act_or_rule="CGST Rules 2017",
    )

    rule_138 = [chunk for chunk in chunks if chunk.citation_key == "CGST_RULE_138"]
    rule_138a = [chunk for chunk in chunks if chunk.citation_key == "CGST_RULE_138A"]
    assert len(rule_138) == 1
    assert len(rule_138a) == 1
    assert "FORM GST EWB-01" in rule_138[0].clause_text
    assert "fifty thousand" not in rule_138[0].clause_text
    assert "E-way rule" not in rule_138[0].clause_text
    assert "Before substitution, the version was" in rule_138[0].footnotes
    assert "exceeding fifty thousand rupees" in rule_138[0].footnotes
    assert "138. E-way rule-" in rule_138[0].footnotes
    assert "tax invoice" in rule_138a[0].clause_text
    assert "tax invoice" not in rule_138[0].footnotes
