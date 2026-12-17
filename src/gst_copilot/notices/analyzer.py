"""Deterministic GST Show Cause Notice (DRC-01 / ASMT-10) parser and statutory checker."""

from __future__ import annotations

import asyncio
import re
from dataclasses import dataclass, field
from datetime import date
from typing import Any

import pymupdf

from gst_copilot.retrieval.search import GSTHybridSearcher, RetrievedClause, parse_gst_query

FORM_RE = re.compile(
    r"\bFORM\s+GST\s+(DRC-01A|DRC-01|ASMT-10|SCN)\b|\b(DRC-01A|DRC-01|ASMT-10)\b",
    re.IGNORECASE,
)
FY_LABEL_RE = re.compile(r"\bFY\s*(20\d{2})\s*[-–/]\s*(\d{2,4})\b", re.IGNORECASE)
ISSUE_DATE_RE = re.compile(
    r"(?:dated?|issue\s*date)\s*[:\-]?\s*(\d{2})[-./](\d{2})[-./](20\d{2})",
    re.IGNORECASE,
)
AMOUNT_RE = re.compile(
    r"(?:total\s+demand|tax\s+demanded|demand\s+of|amount\s+of\s+tax|rs\.?|inr|₹)\s*"
    r"[:\-]?\s*([0-9][0-9,]*(?:\.\d{1,2})?)",
    re.IGNORECASE,
)


@dataclass(slots=True)
class StatutoryCheck:
    """Deterministic statutory defense or procedural check derived from notice metadata."""

    code: str
    title: str
    severity: str  # "relief" | "warning" | "info"
    citation_key: str
    explanation: str


@dataclass(slots=True)
class NoticeMetadata:
    """Structured fields extracted deterministically from a GST Notice / SCN."""

    form_type: str
    financial_year: str | None
    as_of_date_int: int | None
    issue_date: str | None
    invoked_citations: list[str] = field(default_factory=list)
    demanded_amounts: list[str] = field(default_factory=list)
    statutory_checks: list[StatutoryCheck] = field(default_factory=list)


def extract_text_from_pdf_bytes(pdf_bytes: bytes) -> str:
    """Extract clean text from an uploaded GST notice PDF using PyMuPDF."""
    pages: list[str] = []
    with pymupdf.open(stream=pdf_bytes, filetype="pdf") as doc:
        for page in doc:
            pages.append(page.get_text("text"))
    return "\n".join(pages).strip()


def _normalize_fy(start_yr: int, end_part: str) -> tuple[str, int, int]:
    end_yr = int(end_part) if len(end_part) == 4 else (start_yr // 100) * 100 + int(end_part)
    fy_label = f"{start_yr}-{str(end_yr)[-2:]}"
    return fy_label, start_yr, int(f"{end_yr}0331")


def _run_statutory_checks(
    invoked: list[str],
    fy_label: str | None,
    fy_start_year: int | None,
    issue_dt: date | None,
) -> list[StatutoryCheck]:
    """Evaluate statutory time-bars, Section 128A amnesty, Section 16(5), and Section 74A."""
    checks: list[StatutoryCheck] = []
    invoked_set = set(invoked)

    if "CGST_SEC_73" in invoked_set and fy_start_year in (2017, 2018, 2019):
        checks.append(
            StatutoryCheck(
                code="SEC_128A_AMNESTY",
                title="Section 128A Conditional Interest & Penalty Waiver",
                severity="relief",
                citation_key="CGST_SEC_128A",
                explanation=(
                    f"Demand invokes Section 73 for FY {fy_label}. Non-fraud Section 73 "
                    "demands for FY 2017-18 to 2019-20 qualify for interest/penalty waiver "
                    "under Section 128A & Rule 164 (FORM GST SPL-01/02) if full tax is paid "
                    "by the notified cutoff (March 31, 2025)."
                ),
            )
        )

    if "CGST_SEC_16" in invoked_set and fy_start_year in (2017, 2018, 2019, 2020):
        checks.append(
            StatutoryCheck(
                code="SEC_16_5_RETROSPECTIVE",
                title="Section 16(5) Retrospective ITC Time-Limit Relief",
                severity="relief",
                citation_key="CGST_SEC_16",
                explanation=(
                    f"Notice cites Section 16 for FY {fy_label}. Under Section 16(5) "
                    "(retrospective w.e.f. 01.07.2017 via Finance (No. 2) Act, 2024), ITC on "
                    "invoices for FY 2017-18 through FY 2020-21 is allowable if GSTR-3B was "
                    "filed up to November 30, 2021."
                ),
            )
        )

    if "CGST_SEC_74A" in invoked_set and fy_start_year is not None and fy_start_year < 2024:
        checks.append(
            StatutoryCheck(
                code="SEC_74A_WRONG_FY",
                title="Section 74A Applied to Pre-FY 2024-25 Period",
                severity="warning",
                citation_key="CGST_SEC_74A",
                explanation=(
                    f"Section 74A applies prospectively only from FY 2024-25 onwards; for "
                    f"FY {fy_label}, legacy Section 73 or Section 74 governs limitation."
                ),
            )
        )

    if (
        ("CGST_SEC_73" in invoked_set or "CGST_SEC_74" in invoked_set)
        and fy_start_year is not None
        and fy_start_year >= 2024
    ):
        checks.append(
            StatutoryCheck(
                code="LEGACY_73_74_IN_2024_PLUS",
                title="Legacy Section 73/74 Invoked for FY 2024-25+",
                severity="warning",
                citation_key="CGST_SEC_74A",
                explanation=(
                    f"For FY {fy_label}, unified Section 74A (42-month SCN timeline) replaces "
                    "separate Sections 73 and 74."
                ),
            )
        )

    if "CGST_SEC_74A" in invoked_set and fy_start_year is not None and fy_start_year >= 2024:
        checks.append(
            StatutoryCheck(
                code="SEC_74A_LIMITATION",
                title="Section 74A 42-Month SCN Limitation Window",
                severity="info",
                citation_key="CGST_SEC_74A",
                explanation=(
                    "Under Section 74A(2), SCN must be issued within 42 months from the due date "
                    "of the annual return for the financial year."
                ),
            )
        )

    if "CGST_SEC_73" in invoked_set and fy_start_year is not None and issue_dt is not None:
        # Standard annual return due date is Dec 31 of (fy_start_year + 1); 33-month SCN baseline
        std_annual_due = date(fy_start_year + 1, 12, 31)
        months_elapsed = (issue_dt.year - std_annual_due.year) * 12 + (
            issue_dt.month - std_annual_due.month
        )
        if months_elapsed > 33:
            checks.append(
                StatutoryCheck(
                    code="SEC_73_LIMITATION_CHECK",
                    title="Verify Section 73(2) Statutory Limitation & Notification Extensions",
                    severity="warning",
                    citation_key="CGST_SEC_73",
                    explanation=(
                        f"Notice issue date ({issue_dt.isoformat()}) is ~{months_elapsed} months "
                        f"after standard Dec 31 annual return due date for FY {fy_label} "
                        "(baseline 33-month SCN limit; check applicability of CBIC extension "
                        "notifications such as 09/2023-CT and 56/2023-CT)."
                    ),
                )
            )

    return checks


def parse_notice_metadata(redacted_text: str) -> NoticeMetadata:
    """Deterministically extract Form type, FY, dates, invoked sections, and legal checks."""
    form_match = FORM_RE.search(redacted_text)
    form_type = (
        (form_match.group(1) or form_match.group(2)).upper()
        if form_match
        else "GST_NOTICE"
    )

    parsed_query = parse_gst_query(redacted_text)

    fy_label: str | None = None
    fy_start_year: int | None = None
    as_of_date_int: int | None = parsed_query.target_date_int
    fy_match = FY_LABEL_RE.search(redacted_text)
    if fy_match:
        fy_label, fy_start_year, as_of_date_int = _normalize_fy(
            int(fy_match.group(1)), fy_match.group(2)
        )

    issue_dt: date | None = None
    issue_str: str | None = None
    dt_match = ISSUE_DATE_RE.search(redacted_text)
    if dt_match:
        day, month, year = int(dt_match.group(1)), int(dt_match.group(2)), int(dt_match.group(3))
        try:
            issue_dt = date(year, month, day)
            issue_str = issue_dt.isoformat()
        except ValueError:
            issue_dt = None

    amounts = []
    for amt_match in AMOUNT_RE.finditer(redacted_text):
        val = amt_match.group(1)
        if val not in amounts:
            amounts.append(val)
        if len(amounts) >= 5:
            break

    checks = _run_statutory_checks(
        invoked=parsed_query.citation_keys,
        fy_label=fy_label,
        fy_start_year=fy_start_year,
        issue_dt=issue_dt,
    )

    return NoticeMetadata(
        form_type=form_type,
        financial_year=fy_label,
        as_of_date_int=as_of_date_int,
        issue_date=issue_str,
        invoked_citations=parsed_query.citation_keys,
        demanded_amounts=amounts,
        statutory_checks=checks,
    )


async def analyze_notice_text(
    redacted_text: str,
    searcher: GSTHybridSearcher,
    top_k_per_topic: int = 3,
    tenant_id: str = "public",
) -> tuple[NoticeMetadata, list[RetrievedClause], dict[str, Any]]:
    """Parse notice, run parallel point-in-time retrieval, and merge deduplicated clauses."""
    meta = parse_notice_metadata(redacted_text)

    # Build targeted sub-queries: invoked sections (point-in-time) + relief provisions (current)
    tasks = []
    if meta.invoked_citations:
        for cit in meta.invoked_citations[:4]:
            pretty = cit.replace("_SEC_", " Section ").replace("_RULE_", " Rule ")
            tasks.append(
                searcher.search(
                    query=f"{pretty} legal requirements and conditions",
                    top_k=top_k_per_topic,
                    mode="adaptive",
                    as_of_date_int=meta.as_of_date_int,
                    tenant_id=tenant_id,
                )
            )
    else:
        tasks.append(
            searcher.search(
                query=redacted_text[:450],
                top_k=6,
                mode="adaptive",
                as_of_date_int=meta.as_of_date_int,
                tenant_id=tenant_id,
            )
        )

    for chk in meta.statutory_checks:
        if chk.citation_key not in meta.invoked_citations:
            pretty = chk.citation_key.replace("_SEC_", " Section ").replace("_RULE_", " Rule ")
            tasks.append(
                searcher.search(
                    query=f"{pretty} applicability and relief conditions",
                    top_k=2,
                    mode="adaptive",
                    as_of_date_int=None,  # Current relief statute (e.g., Sec 128A / Sec 16(5))
                    tenant_id=tenant_id,
                )
            )

    responses = await asyncio.gather(*tasks)

    seen_ids: set[str] = set()
    merged_clauses: list[RetrievedClause] = []
    retrieval_ms_total = 0.0
    for resp in responses:
        retrieval_ms_total += float(resp.latency_ms.get("total_ms", 0.0))
        for clause in resp.clauses:
            if clause.chunk_id not in seen_ids:
                seen_ids.add(clause.chunk_id)
                merged_clauses.append(clause)

    merged_clauses = merged_clauses[:10]
    timing = {
        "fanout_queries": len(tasks),
        "retrieval_total_ms": round(retrieval_ms_total, 2),
    }
    return meta, merged_clauses, timing
