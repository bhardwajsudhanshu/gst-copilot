"""Automated CBIC & GST Council portal watcher with SHA-256 diffing and bitemporal sync."""

from __future__ import annotations

import hashlib
import re
from dataclasses import asdict, dataclass, field
from datetime import date, datetime
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urljoin, urlparse

import httpx
import pymupdf
import truststore
from sqlalchemy import select

from gst_copilot.config import get_settings
from gst_copilot.db.models import AmendmentEdge, CbicSyncItem, LegalDocument
from gst_copilot.db.session import tenant_session
from gst_copilot.ingestion.amendment_extractor import _parse_indian_date
from gst_copilot.ingestion.pipeline import compute_sha256, ingest_pdf
from gst_copilot.retrieval.search import RULE_QUERY_RE, SEC_QUERY_RE
from gst_copilot.retrieval.semantic_cache import SemanticQueryCache

truststore.inject_into_ssl()

DEFAULT_WATCH_PAGES: tuple[tuple[str, str], ...] = (
    ("gstcouncil_circulars", "https://gstcouncil.gov.in/en/circularsadvisory"),
    ("gstcouncil_home", "https://gstcouncil.gov.in/"),
    ("cbic_gst_home", "https://cbic-gst.gov.in/"),
)

PDF_HREF_RE = re.compile(r"href=['\"]([^'\"]+\.pdf(?:\?[^'\"]*)?)['\"]", re.IGNORECASE)
NOTIF_NO_RE = re.compile(
    r"(Notification\s+No\.?\s*\d+/\d{4}\s*[-–]?\s*(?:Central\s+Tax\s*\(Rate\)|"
    r"Central\s+Tax|Integrated\s+Tax(?:\s*\(Rate\))?|CT(?:\(R\))?|IT(?:\(R\))?))",
    re.IGNORECASE,
)
CIRCULAR_NO_RE = re.compile(
    r"(Circular\s+No\.?\s*\d+(?:/\d+){0,2}[-–]?(?:GST|CGST)?)",
    re.IGNORECASE,
)
ADVISORY_NO_RE = re.compile(r"(Advisory\s+No\.?\s*\d+\s*(?:of\s*\d{4})?)", re.IGNORECASE)
WEF_DATE_RE = re.compile(
    r"(?:w\.e\.f\.?|with\s+effect\s+from|effective\s+from)\s*[:\-]?\s*(\d{2}[./-]\d{2}[./-]\d{4})",
    re.IGNORECASE,
)
DATED_RE = re.compile(r"\bdated\s*[:\-]?\s*(\d{2}[./-]\d{2}[./-]\d{4})", re.IGNORECASE)
LONG_DATE_RE = re.compile(
    r"\b(\d{1,2})(?:st|nd|rd|th)?\s+"
    r"(January|February|March|April|May|June|July|August|September|October|November|December)"
    r",?\s+(20\d{2})\b",
    re.IGNORECASE,
)
IGNORED_PDF_KEYWORDS = ("vacancy", "recruitment", "tender", "citizens_charter", "hierarchy")
BROWSER_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)


@dataclass(slots=True)
class DiscoveredPdfCandidate:
    """Candidate regulatory PDF link found on a government portal page."""

    source_portal: str
    source_url: str
    filename: str


@dataclass(slots=True)
class ParsedNotificationMeta:
    """Metadata and target statutory citations extracted from a notification PDF."""

    doc_type: str
    doc_number: str
    title: str
    effective_date: date
    target_citations: list[str] = field(default_factory=list)


@dataclass(slots=True)
class SyncItemOutcome:
    """Outcome for a single scanned or ingested CBIC / GST Council PDF."""

    source_url: str
    source_portal: str
    doc_id: str | None
    doc_number: str
    title: str
    effective_date: str | None
    target_citations: list[str]
    sha256: str
    chunks_indexed: int
    status: str
    error_message: str = ""


def _parse_long_english_date(raw_text: str) -> date | None:
    match = LONG_DATE_RE.search(raw_text)
    if not match:
        return None
    day_s, month_s, year_s = match.groups()
    try:
        return datetime.strptime(f"{int(day_s):02d} {month_s.title()} {year_s}", "%d %B %Y").date()
    except ValueError:
        return None


def parse_notification_metadata(text: str, filename_hint: str = "") -> ParsedNotificationMeta:
    """Extract notification/circular number, effective date, and referenced GST sections/rules."""
    compact = re.sub(r"[ \t]+", " ", text or "")
    lines = [ln.strip() for ln in compact.splitlines() if len(ln.strip()) >= 8]

    notif_match = NOTIF_NO_RE.search(compact)
    circ_match = CIRCULAR_NO_RE.search(compact)
    adv_match = ADVISORY_NO_RE.search(compact)

    if notif_match:
        doc_number = re.sub(r"\s+", " ", notif_match.group(1)).strip()
        doc_type = "notification_ctr" if "rate" in doc_number.lower() else "notification_ct"
    elif circ_match:
        doc_number = re.sub(r"\s+", " ", circ_match.group(1)).strip()
        doc_type = "circular"
    elif adv_match:
        doc_number = re.sub(r"\s+", " ", adv_match.group(1)).strip()
        doc_type = "advisory"
    else:
        doc_number = filename_hint or "CBIC GST Update"
        doc_type = "circular" if "circular" in filename_hint.lower() else "notification_ct"

    eff_date: date | None = None
    wef_m = WEF_DATE_RE.search(compact)
    if wef_m:
        eff_date = _parse_indian_date(wef_m.group(1))
    if eff_date is None:
        dated_m = DATED_RE.search(compact)
        if dated_m:
            eff_date = _parse_indian_date(dated_m.group(1))
    if eff_date is None:
        eff_date = _parse_long_english_date(compact[:2500]) or date.today()

    title = doc_number
    for ln in lines[:12]:
        low_ln = ln.lower()
        if len(ln) > 15 and not low_ln.startswith(("government of india", "ministry of finance")):
            title = ln[:190]
            break

    low_all = compact.lower()
    is_igst = "integrated goods and services tax" in low_all or "igst act" in low_all
    act_prefix = "IGST" if is_igst and "cgst" not in low_all else "CGST"
    citations: list[str] = []
    for sec in SEC_QUERY_RE.findall(compact):
        key = f"{act_prefix}_SEC_{sec.upper()}"
        if key not in citations:
            citations.append(key)
    for rule in RULE_QUERY_RE.findall(compact):
        key = f"{act_prefix}_RULE_{rule.upper()}"
        if key not in citations:
            citations.append(key)

    return ParsedNotificationMeta(
        doc_type=doc_type,
        doc_number=doc_number[:120],
        title=title,
        effective_date=eff_date,
        target_citations=citations[:15],
    )


def _extract_pdf_text_and_sha(pdf_path: Path) -> tuple[str, str]:
    sha = compute_sha256(pdf_path)
    parts: list[str] = []
    with pymupdf.open(pdf_path) as doc:
        for page in doc[:8]:
            parts.append(page.get_text("text") or "")
    return "\n".join(parts), sha


def _make_doc_id(doc_number: str, sha256_hex: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "_", doc_number.lower()).strip("_")[:60] or "cbic_update"
    return f"watch_{slug}_{sha256_hex[:8]}"[:120]


def _is_relevant_gst_pdf(full_url: str) -> bool:
    lower = unquote(full_url).lower()
    return not any(tok in lower for tok in IGNORED_PDF_KEYWORDS)


async def discover_portal_pdfs(
    pages: tuple[tuple[str, str], ...] = DEFAULT_WATCH_PAGES,
    limit: int = 12,
    client: httpx.AsyncClient | None = None,
) -> list[DiscoveredPdfCandidate]:
    """Scan public GST Council / CBIC pages and return deduplicated candidate PDF URLs."""
    candidates: list[DiscoveredPdfCandidate] = []
    seen_urls: set[str] = set()
    owns_client = client is None
    http = client or httpx.AsyncClient(
        timeout=20.0,
        follow_redirects=True,
        headers={"User-Agent": BROWSER_UA},
    )
    try:
        for portal_name, page_url in pages:
            try:
                resp = await http.get(page_url)
                resp.raise_for_status()
            except Exception:
                continue
            for match in PDF_HREF_RE.finditer(resp.text):
                raw_href = match.group(1).strip()
                abs_url = urljoin(str(resp.url), raw_href)
                if abs_url in seen_urls or not _is_relevant_gst_pdf(abs_url):
                    continue
                seen_urls.add(abs_url)
                fname = Path(unquote(urlparse(abs_url).path)).name or "cbic_notice.pdf"
                candidates.append(
                    DiscoveredPdfCandidate(
                        source_portal=portal_name,
                        source_url=abs_url,
                        filename=fname,
                    )
                )
                if len(candidates) >= limit:
                    return candidates
    finally:
        if owns_client:
            await http.aclose()
    return candidates


async def _record_sync_outcome(outcome: SyncItemOutcome, local_pdf_path: str = "") -> None:
    async with tenant_session("public") as session:
        existing = await session.scalar(
            select(CbicSyncItem).where(CbicSyncItem.sha256 == outcome.sha256)
        )
        if existing is not None:
            if outcome.status != "skipped":
                existing.status = outcome.status
                existing.chunks_indexed = outcome.chunks_indexed
                existing.error_message = outcome.error_message
            return

        session.add(
            CbicSyncItem(
                source_url=outcome.source_url,
                source_portal=outcome.source_portal,
                doc_id=outcome.doc_id,
                doc_number=outcome.doc_number[:128],
                title=outcome.title,
                effective_date=(
                    date.fromisoformat(outcome.effective_date)
                    if outcome.effective_date
                    else None
                ),
                target_citations=outcome.target_citations,
                sha256=outcome.sha256,
                local_pdf_path=local_pdf_path,
                chunks_indexed=outcome.chunks_indexed,
                status=outcome.status,
                error_message=outcome.error_message,
            )
        )


async def _ingest_or_record_pdf(
    pdf_path: Path,
    source_url: str,
    source_portal: str,
    filename_hint: str,
    auto_ingest: bool,
    redis_cache: SemanticQueryCache | None = None,
) -> SyncItemOutcome:
    raw_text, sha_hex = _extract_pdf_text_and_sha(pdf_path)

    async with tenant_session("public") as session:
        already_synced = await session.scalar(
            select(CbicSyncItem).where(CbicSyncItem.sha256 == sha_hex)
        )
        already_doc = await session.scalar(
            select(LegalDocument).where(LegalDocument.sha256 == sha_hex)
        )
        if already_synced is not None or already_doc is not None:
            return SyncItemOutcome(
                source_url=source_url,
                source_portal=source_portal,
                doc_id=already_doc.doc_id if already_doc else already_synced.doc_id,  # type: ignore[union-attr]
                doc_number=already_doc.doc_number if already_doc else already_synced.doc_number,  # type: ignore[union-attr]
                title=already_doc.title if already_doc else already_synced.title,  # type: ignore[union-attr]
                effective_date=(
                    already_synced.effective_date.isoformat()
                    if already_synced and already_synced.effective_date
                    else None
                ),
                target_citations=already_synced.target_citations if already_synced else [],
                sha256=sha_hex,
                chunks_indexed=0,
                status="skipped",
            )

    meta = parse_notification_metadata(raw_text, filename_hint=filename_hint)
    doc_id = _make_doc_id(meta.doc_number, sha_hex)

    if not auto_ingest:
        outcome = SyncItemOutcome(
            source_url=source_url,
            source_portal=source_portal,
            doc_id=doc_id,
            doc_number=meta.doc_number,
            title=meta.title,
            effective_date=meta.effective_date.isoformat(),
            target_citations=meta.target_citations,
            sha256=sha_hex,
            chunks_indexed=0,
            status="discovered",
        )
        await _record_sync_outcome(outcome, local_pdf_path=str(pdf_path))
        return outcome

    act_label = "IGST Act 2017" if meta.doc_type == "notification_it" else "CGST Act & Rules 2017"
    chunks = await ingest_pdf(
        pdf_path=pdf_path,
        doc_id=doc_id,
        doc_type=meta.doc_type,
        doc_number=meta.doc_number,
        title=meta.title,
        act_or_rule=act_label,
        effective_from=meta.effective_date,
        source_url=source_url,
        replace_existing=False,
        tenant_id="public",
    )

    if chunks > 0 and meta.target_citations:
        async with tenant_session("public") as session:
            doc_exists = await session.scalar(
                select(LegalDocument.doc_id).where(LegalDocument.doc_id == doc_id)
            )
            if doc_exists is not None:
                for cit in meta.target_citations:
                    session.add(
                        AmendmentEdge(
                            source_doc_id=doc_id,
                            target_citation_key=cit,
                            relation="amends",
                            effective_date=meta.effective_date,
                            notes=f"Auto-linked by CBIC watcher from {meta.doc_number}",
                        )
                    )

    if chunks > 0 and redis_cache is not None:
        await redis_cache.invalidate_all()

    status = "ingested" if chunks > 0 else "empty_text"
    outcome = SyncItemOutcome(
        source_url=source_url,
        source_portal=source_portal,
        doc_id=doc_id,
        doc_number=meta.doc_number,
        title=meta.title,
        effective_date=meta.effective_date.isoformat(),
        target_citations=meta.target_citations,
        sha256=sha_hex,
        chunks_indexed=chunks,
        status=status,
    )
    await _record_sync_outcome(outcome, local_pdf_path=str(pdf_path))
    return outcome


async def run_cbic_watch(
    limit: int = 8,
    auto_ingest: bool = True,
    scan_portals: bool = True,
    watch_dir: Path | None = None,
    pdf_urls: list[str] | None = None,
    http_client: httpx.AsyncClient | None = None,
    redis_cache: SemanticQueryCache | None = None,
) -> dict[str, Any]:
    """Run an end-to-end CBIC/GST portal + local watch folder diff & sync pass ($0 LLM cost)."""
    settings = get_settings()
    dest_dir = watch_dir or (settings.raw_pdf_dir / "cbic_watch")
    dest_dir.mkdir(parents=True, exist_ok=True)

    outcomes: list[SyncItemOutcome] = []

    # 1. Process any local PDFs placed inside watch_dir first
    for local_pdf in sorted(dest_dir.glob("*.pdf")):
        try:
            out = await _ingest_or_record_pdf(
                pdf_path=local_pdf,
                source_url=f"file://{local_pdf}",
                source_portal="local_watch_dir",
                filename_hint=local_pdf.stem,
                auto_ingest=auto_ingest,
                redis_cache=redis_cache,
            )
            outcomes.append(out)
        except Exception as exc:
            err_sha = hashlib.sha256(str(local_pdf).encode()).hexdigest()
            fail_out = SyncItemOutcome(
                source_url=f"file://{local_pdf}",
                source_portal="local_watch_dir",
                doc_id=None,
                doc_number=local_pdf.stem,
                title=local_pdf.stem,
                effective_date=None,
                target_citations=[],
                sha256=err_sha,
                chunks_indexed=0,
                status="failed",
                error_message=str(exc)[:400],
            )
            outcomes.append(fail_out)

    # 2. Discover remote PDFs from portals + any explicit pdf_urls
    candidates: list[DiscoveredPdfCandidate] = []
    if pdf_urls:
        for u in pdf_urls:
            candidates.append(
                DiscoveredPdfCandidate(
                    source_portal="manual_url",
                    source_url=u,
                    filename=Path(unquote(urlparse(u).path)).name or "cbic_manual.pdf",
                )
            )

    owns_client = http_client is None
    client = http_client or httpx.AsyncClient(
        timeout=25.0,
        follow_redirects=True,
        headers={"User-Agent": BROWSER_UA},
    )
    try:
        if scan_portals:
            candidates.extend(await discover_portal_pdfs(limit=limit, client=client))

        for cand in candidates[:limit]:
            try:
                resp = await client.get(cand.source_url)
                resp.raise_for_status()
                pdf_bytes = resp.content
                if not pdf_bytes.startswith(b"%PDF"):
                    continue
                sha_hex = hashlib.sha256(pdf_bytes).hexdigest()
                slug = re.sub(r"[^a-z0-9]+", "_", Path(cand.filename).stem.lower()).strip("_")[:48]
                local_file = dest_dir / f"{slug or 'notice'}_{sha_hex[:8]}.pdf"
                if not local_file.exists():
                    local_file.write_bytes(pdf_bytes)

                out = await _ingest_or_record_pdf(
                    pdf_path=local_file,
                    source_url=cand.source_url,
                    source_portal=cand.source_portal,
                    filename_hint=cand.filename,
                    auto_ingest=auto_ingest,
                    redis_cache=redis_cache,
                )
                outcomes.append(out)
            except Exception as exc:
                err_sha = hashlib.sha256(cand.source_url.encode()).hexdigest()
                fail_out = SyncItemOutcome(
                    source_url=cand.source_url,
                    source_portal=cand.source_portal,
                    doc_id=None,
                    doc_number=cand.filename[:80],
                    title=cand.filename,
                    effective_date=None,
                    target_citations=[],
                    sha256=err_sha,
                    chunks_indexed=0,
                    status="failed",
                    error_message=str(exc)[:400],
                )
                outcomes.append(fail_out)
    finally:
        if owns_client:
            await client.aclose()

    return {
        "scanned_count": len(outcomes),
        "ingested_count": sum(1 for o in outcomes if o.status == "ingested"),
        "discovered_count": sum(1 for o in outcomes if o.status == "discovered"),
        "skipped_count": sum(1 for o in outcomes if o.status == "skipped"),
        "failed_count": sum(1 for o in outcomes if o.status == "failed"),
        "items": [asdict(o) for o in outcomes],
    }
