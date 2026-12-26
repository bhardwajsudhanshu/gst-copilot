"""Extracts CBIC notification amendment footnotes into PostgreSQL AmendmentEdge graph."""

from __future__ import annotations

import asyncio
import hashlib
import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from sqlalchemy import select

from gst_copilot.db.models import AmendmentEdge, LegalDocument, ProvisionVersion
from gst_copilot.db.session import get_session_factory

# Matches Indian Bare Act / NACIN footnotes like:
# "1 Substituted (w.e.f. 01.10.2022) vide Notification No. 19/2022- CT dated 28.09.2022"
# "1 Inserted (w.e.f. 01.01.2021) vide Notification No. 94/2020-CT dated 22.12.2020"
FOOTNOTE_AMEND_RE = re.compile(
    r"(Substituted|Inserted|Omitted)[ \t]*"
    r"(?:\(\s*w\.e\.f\.?\s*(\d{2}[./-]\d{2}[./-]\d{4})\s*\)|w\.e\.f\.?\s*(\d{2}[./-]\d{2}[./-]\d{4}))?"
    r"[^\n]*?Notification\s+No\.?\s*(\d+/\d{4})\s*[-–]?\s*(CT(?:\(R\)|R|\s*Rate)?|IT(?:\(R\))?)?"
    r"(?:\s+dated\s+(\d{2}[./-]\d{2}[./-]\d{4}))?",
    re.IGNORECASE,
)


@dataclass(slots=True)
class ExtractedAmendment:
    """Structured regulatory amendment edge parsed from bare-act footnote text."""

    target_citation_key: str
    relation: str
    notification_number: str
    source_doc_id: str
    effective_date: date
    notes: str


def _parse_indian_date(raw: str | None) -> date | None:
    if not raw:
        return None
    parts = re.split(r"[./-]", raw.strip())
    if len(parts) != 3:
        return None
    day, month, year = int(parts[0]), int(parts[1]), int(parts[2])
    try:
        return date(year, month, day)
    except ValueError:
        return None


def _normalize_relation(action: str) -> str:
    lower = action.lower()
    if lower == "inserted":
        return "inserts"
    if lower == "omitted":
        return "omits"
    return "amends"


def _normalize_notif_doc_id(notif_no: str, tax_type: str | None) -> tuple[str, str]:
    num_slug = notif_no.replace("/", "_")
    tt = (tax_type or "CT").upper().replace(" ", "")
    if "IT" in tt:
        suffix = "itr" if "R" in tt else "it"
    elif "R" in tt:
        suffix = "ctr"
    else:
        suffix = "ct"
    return f"notif_{num_slug}_{suffix}", f"{notif_no}-{tt}"


def extract_amendments_from_text(
    citation_key: str, clause_text: str
) -> list[ExtractedAmendment]:
    """Parse CBIC notification amendment citations embedded inside a statutory chunk."""
    results: list[ExtractedAmendment] = []
    seen: set[tuple[str, str, date]] = set()

    for match in FOOTNOTE_AMEND_RE.finditer(clause_text):
        action, wef1, wef2, notif_no, tax_type, issue_raw = match.groups()
        eff_date = _parse_indian_date(wef1 or wef2) or _parse_indian_date(issue_raw)
        if eff_date is None:
            continue

        source_doc_id, display_no = _normalize_notif_doc_id(notif_no, tax_type)
        relation = _normalize_relation(action)
        dedup_key = (source_doc_id, citation_key, eff_date)
        if dedup_key in seen:
            continue
        seen.add(dedup_key)

        snippet = re.sub(r"\s+", " ", match.group(0)).strip()[:240]
        results.append(
            ExtractedAmendment(
                target_citation_key=citation_key,
                relation=relation,
                notification_number=display_no,
                source_doc_id=source_doc_id,
                effective_date=eff_date,
                notes=snippet,
            )
        )
    return results


def extract_amendments_for_provision(
    citation_key: str, clause_text: str, footnotes: str = ""
) -> list[ExtractedAmendment]:
    """Parse amendment citations from operative clause text plus separated footnotes."""
    combined = "\n".join(part for part in (clause_text, footnotes) if part)
    return extract_amendments_from_text(citation_key, combined)


async def backfill_amendments_from_db() -> int:
    """Scan existing ProvisionVersion clauses and populate LegalDocument stubs + AmendmentEdges."""
    factory = get_session_factory()
    async with factory() as session:
        rows = (
            await session.execute(
                select(
                    ProvisionVersion.citation_key,
                    ProvisionVersion.clause_text,
                    ProvisionVersion.footnotes,
                )
            )
        ).all()

        extracted: list[ExtractedAmendment] = []
        for citation_key, clause_text, footnotes in rows:
            extracted.extend(
                extract_amendments_for_provision(citation_key, clause_text, footnotes or "")
            )

        if not extracted:
            return 0

        existing_docs = set(await session.scalars(select(LegalDocument.doc_id)))
        existing_edges = set(
            (r[0], r[1], r[2])
            for r in (
                await session.execute(
                    select(
                        AmendmentEdge.source_doc_id,
                        AmendmentEdge.target_citation_key,
                        AmendmentEdge.effective_date,
                    )
                )
            ).all()
        )

        added_edges = 0
        for item in extracted:
            if item.source_doc_id not in existing_docs:
                stub_sha = hashlib.sha256(f"stub:{item.source_doc_id}".encode()).hexdigest()
                session.add(
                    LegalDocument(
                        doc_id=item.source_doc_id,
                        doc_type="notification_ct",
                        doc_number=item.notification_number,
                        title=f"CBIC Notification No. {item.notification_number}",
                        effective_date=item.effective_date,
                        sha256=stub_sha,
                        local_pdf_path=str(Path("data/raw_pdfs") / f"{item.source_doc_id}.pdf"),
                        metadata_json={"stub": True, "extracted_from_footnote": True},
                    )
                )
                existing_docs.add(item.source_doc_id)

        await session.flush()

        for item in extracted:
            edge_key = (item.source_doc_id, item.target_citation_key, item.effective_date)
            if edge_key not in existing_edges:
                session.add(
                    AmendmentEdge(
                        source_doc_id=item.source_doc_id,
                        target_citation_key=item.target_citation_key,
                        relation=item.relation,
                        effective_date=item.effective_date,
                        notes=item.notes,
                    )
                )
                existing_edges.add(edge_key)
                added_edges += 1

        await session.commit()
        return added_edges


if __name__ == "__main__":
    count = asyncio.run(backfill_amendments_from_db())
    print(f"[OK] Backfilled {count} CBIC amendment edges into PostgreSQL")
