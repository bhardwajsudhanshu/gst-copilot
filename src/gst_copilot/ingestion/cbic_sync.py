"""Bitemporal provision superseding engine and CBIC portal notification feed fetcher."""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import re
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path

import httpx
import truststore
from qdrant_client import models
from sqlalchemy import func, select

from gst_copilot.db.models import AmendmentEdge, LegalDocument, ProvisionVersion
from gst_copilot.db.qdrant_store import DENSE_VECTOR_NAME, SPARSE_VECTOR_NAME, QdrantHybridStore
from gst_copilot.db.session import tenant_session
from gst_copilot.ingestion.embedder import get_embedder
from gst_copilot.ingestion.pipeline import ingest_pdf
from gst_copilot.retrieval.semantic_cache import SemanticQueryCache

truststore.inject_into_ssl()

CBIC_NOTIF_PAGE = "https://taxinformation.cbic.gov.in/content-page/explore-notification"
PDF_LINK_RE = re.compile(r'href=["\']([^"\']+\.pdf[^"\']*)["\']', re.IGNORECASE)


@dataclass(slots=True)
class SupersedeResult:
    """Summary of bitemporal database + Qdrant version transition."""

    new_doc_id: str
    new_chunk_id: str
    target_citation_key: str
    superseded_count: int
    version_num: int
    effective_from: str


async def apply_provision_amendment(
    new_doc_id: str,
    doc_type: str,
    doc_number: str,
    title: str,
    act_or_rule: str,
    target_citation_key: str,
    section_or_rule: str,
    effective_from: date,
    new_clause_text: str,
    relation: str = "amends",
    notes: str = "",
    local_pdf_path: str = "",
    supersede_existing: bool = True,
    tenant_id: str = "public",
    redis_cache: SemanticQueryCache | None = None,
) -> SupersedeResult:
    """Apply an amendment: either supersede prior active versions or insert an addendum."""
    citation_key = target_citation_key.upper()
    prev_end_date = effective_from - timedelta(days=1)
    prev_end_int = int(prev_end_date.strftime("%Y%m%d"))
    eff_from_int = int(effective_from.strftime("%Y%m%d"))

    qdrant = QdrantHybridStore()
    await qdrant.ensure_collection()

    try:
        async with tenant_session(tenant_id) as session:
            # 1. Upsert or reuse amending LegalDocument record
            doc_sha = hashlib.sha256(
                f"{new_doc_id}:{doc_number}:{new_clause_text}".encode()
            ).hexdigest()
            existing_doc = await session.scalar(
                select(LegalDocument).where(LegalDocument.doc_id == new_doc_id)
            )
            if existing_doc is None:
                session.add(
                    LegalDocument(
                        doc_id=new_doc_id,
                        tenant_id=tenant_id,
                        doc_type=doc_type,
                        doc_number=doc_number,
                        title=title,
                        issue_date=effective_from,
                        effective_date=effective_from,
                        sha256=doc_sha,
                        local_pdf_path=local_pdf_path or f"data/raw_pdfs/{new_doc_id}.pdf",
                        metadata_json={"bitemporal_amendment": True},
                    )
                )
            else:
                existing_doc.title = title
                existing_doc.effective_date = effective_from
                existing_doc.metadata_json = {
                    **(existing_doc.metadata_json or {}),
                    "stub": False,
                    "bitemporal_amendment": True,
                }
            await session.flush()

            max_ver = await session.scalar(
                select(func.max(ProvisionVersion.version_num)).where(
                    ProvisionVersion.citation_key == citation_key
                )
            )
            next_version = int(max_ver or 0) + 1
            new_chunk_id = f"{new_doc_id}_v{next_version}_{citation_key}_0001"

            existing_chunk = await session.scalar(
                select(ProvisionVersion).where(
                    ProvisionVersion.doc_id == new_doc_id,
                    ProvisionVersion.citation_key == citation_key,
                )
            )
            if existing_chunk is not None:
                return SupersedeResult(
                    new_doc_id=new_doc_id,
                    new_chunk_id=existing_chunk.chunk_id,
                    target_citation_key=citation_key,
                    superseded_count=0,
                    version_num=existing_chunk.version_num,
                    effective_from=effective_from.isoformat(),
                )

            # 2. Optionally close currently active versions of target_citation_key
            superseded_chunk_ids: list[str] = []
            if supersede_existing:
                active_rows = (
                    await session.scalars(
                        select(ProvisionVersion).where(
                            ProvisionVersion.citation_key == citation_key,
                            ProvisionVersion.is_current.is_(True),
                        )
                    )
                ).all()

                for row in active_rows:
                    row.effective_to = prev_end_date
                    row.is_current = False
                    row.status = "amended"
                    row.amended_by_doc_id = new_doc_id
                    superseded_chunk_ids.append(row.chunk_id)

            text_sha = hashlib.sha256(new_clause_text.encode("utf-8")).hexdigest()
            session.add(
                ProvisionVersion(
                    tenant_id=tenant_id,
                    doc_id=new_doc_id,
                    act_or_rule=act_or_rule,
                    citation_key=citation_key,
                    section_or_rule=section_or_rule,
                    parent_heading=f"Amended via {doc_number}",
                    version_num=next_version,
                    effective_from=effective_from,
                    effective_to=None,
                    is_current=True,
                    status="active",
                    chunk_id=new_chunk_id,
                    text_sha256=text_sha,
                    page_no=1,
                    bbox_json=[],
                    clause_text=new_clause_text,
                )
            )

            session.add(
                AmendmentEdge(
                    source_doc_id=new_doc_id,
                    target_citation_key=citation_key,
                    relation=relation,
                    effective_date=effective_from,
                    notes=notes or f"{relation} via {doc_number} (w.e.f. {effective_from})",
                )
            )

            # 3. Update Qdrant superseded payloads and index the new active vector
            if superseded_chunk_ids:
                await qdrant.mark_superseded(superseded_chunk_ids, effective_to_int=prev_end_int)

            embedder = get_embedder()
            embed_input = f"{section_or_rule}\n{new_clause_text}".strip()
            dense_vecs, sparse_vecs = await asyncio.to_thread(
                embedder.embed_documents, [embed_input]
            )
            point = models.PointStruct(
                id=qdrant.point_id_for_chunk(new_chunk_id),
                vector={
                    DENSE_VECTOR_NAME: dense_vecs[0],
                    SPARSE_VECTOR_NAME: models.SparseVector(
                        indices=sparse_vecs[0].indices,
                        values=sparse_vecs[0].values,
                    ),
                },
                payload={
                    "tenant_id": tenant_id,
                    "chunk_id": new_chunk_id,
                    "doc_id": new_doc_id,
                    "doc_type": doc_type,
                    "act_or_rule": act_or_rule,
                    "citation_key": citation_key,
                    "section_or_rule": section_or_rule,
                    "parent_heading": f"Amended via {doc_number}",
                    "effective_from": eff_from_int,
                    "effective_to": 99991231,
                    "is_current": True,
                    "page_no": 1,
                    "bboxes": [],
                    "text": new_clause_text,
                },
            )
            await qdrant.upsert_chunks([point])

        if redis_cache is not None:
            await redis_cache.invalidate_all()

        return SupersedeResult(
            new_doc_id=new_doc_id,
            new_chunk_id=new_chunk_id,
            target_citation_key=citation_key,
            superseded_count=len(superseded_chunk_ids),
            version_num=next_version,
            effective_from=effective_from.isoformat(),
        )
    finally:
        await qdrant.close()


async def discover_cbic_pdf_links(url: str = CBIC_NOTIF_PAGE, limit: int = 20) -> list[str]:
    """Fetch public CBIC portal page and extract candidate notification PDF URLs."""
    async with httpx.AsyncClient(timeout=20.0, follow_redirects=True) as client:
        resp = await client.get(url)
        resp.raise_for_status()
        links: list[str] = []
        for match in PDF_LINK_RE.finditer(resp.text):
            href = match.group(1)
            if href not in links:
                links.append(href)
            if len(links) >= limit:
                break
        return links


async def sync_updates_folder(
    updates_dir: Path,
    default_effective_from: date | None = None,
) -> int:
    """Ingest any dropped CBIC update PDFs inside updates_dir idempotently via SHA256."""
    if not updates_dir.exists():
        return 0
    total_chunks = 0
    eff = default_effective_from or date.today()
    for pdf in sorted(updates_dir.glob("*.pdf")):
        doc_id = re.sub(r"[^a-z0-9_]+", "_", pdf.stem.lower()).strip("_")[:100]
        total_chunks += await ingest_pdf(
            pdf_path=pdf,
            doc_id=doc_id,
            doc_type="notification_ct",
            doc_number=pdf.stem,
            title=pdf.stem.replace("_", " ").replace("-", " "),
            act_or_rule="CGST Rules 2017",
            effective_from=eff,
        )
    return total_chunks


def _cli() -> None:
    parser = argparse.ArgumentParser(description="Apply a bitemporal GST amendment or scan CBIC.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    scan = sub.add_parser("scan-cbic", help="List PDF links from CBIC portal")
    scan.add_argument("--limit", type=int, default=15)

    folder = sub.add_parser("sync-folder", help="Ingest all PDFs dropped into an updates folder")
    folder.add_argument("--dir", type=Path, default=Path("data/raw_pdfs/updates"))
    folder.add_argument("--effective-from", default=None, help="YYYY-MM-DD")

    watch = sub.add_parser("watch-cbic", help="Scan GST portals/watch dir and auto-ingest diffs")
    watch.add_argument("--limit", type=int, default=8)
    watch.add_argument("--dry-run", action="store_true")
    watch.add_argument("--no-portals", action="store_true")

    amend = sub.add_parser("supersede", help="Supersede a provision with a new notification")
    amend.add_argument("--new-doc-id", required=True)
    amend.add_argument("--doc-type", default="notification_ct")
    amend.add_argument("--doc-number", required=True)
    amend.add_argument("--title", required=True)
    amend.add_argument("--act-or-rule", default="CGST Rules 2017")
    amend.add_argument("--citation-key", required=True)
    amend.add_argument("--section-or-rule", required=True)
    amend.add_argument("--effective-from", required=True, help="YYYY-MM-DD")
    amend.add_argument("--text", required=True)
    amend.add_argument("--append-only", action="store_true")
    args = parser.parse_args()

    if args.cmd == "scan-cbic":
        urls = asyncio.run(discover_cbic_pdf_links(limit=args.limit))
        for u in urls:
            print(u)
    elif args.cmd == "sync-folder":
        eff = date.fromisoformat(args.effective_from) if args.effective_from else None
        cnt = asyncio.run(sync_updates_folder(args.dir, default_effective_from=eff))
        print(f"[OK] Synced {cnt} chunks from {args.dir}")
    elif args.cmd == "watch-cbic":
        from gst_copilot.ingestion.cbic_watcher import run_cbic_watch

        summary = asyncio.run(
            run_cbic_watch(
                limit=args.limit,
                auto_ingest=not args.dry_run,
                scan_portals=not args.no_portals,
            )
        )
        print(summary)
    elif args.cmd == "supersede":
        res = asyncio.run(
            apply_provision_amendment(
                new_doc_id=args.new_doc_id,
                doc_type=args.doc_type,
                doc_number=args.doc_number,
                title=args.title,
                act_or_rule=args.act_or_rule,
                target_citation_key=args.citation_key,
                section_or_rule=args.section_or_rule,
                effective_from=date.fromisoformat(args.effective_from),
                new_clause_text=args.text,
                supersede_existing=not args.append_only,
            )
        )
        print(res)


if __name__ == "__main__":
    _cli()
