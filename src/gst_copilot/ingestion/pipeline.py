"""End-to-end idempotent PDF ingestion pipeline into PostgreSQL + Qdrant."""

from __future__ import annotations

import argparse
import asyncio
import hashlib
from datetime import date
from pathlib import Path

from qdrant_client import models
from sqlalchemy import delete, select

from gst_copilot.config import get_settings
from gst_copilot.db.models import LegalDocument, ProvisionVersion
from gst_copilot.db.qdrant_store import DENSE_VECTOR_NAME, SPARSE_VECTOR_NAME, QdrantHybridStore
from gst_copilot.db.session import tenant_session
from gst_copilot.ingestion.embedder import get_embedder
from gst_copilot.ingestion.legal_chunker import LegalPDFChunker


def compute_sha256(file_path: Path) -> str:
    """Compute SHA-256 digest for document deduplication."""
    digest = hashlib.sha256()
    with file_path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def date_to_int(value: date | None, default: int = 99991231) -> int:
    """Convert a Python date to YYYYMMDD integer for fast Qdrant numeric range filtering."""
    if value is None:
        return default
    return int(value.strftime("%Y%m%d"))


async def ingest_pdf(
    pdf_path: Path,
    doc_id: str,
    doc_type: str,
    doc_number: str,
    title: str,
    act_or_rule: str,
    effective_from: date,
    effective_to: date | None = None,
    issue_date: date | None = None,
    source_url: str | None = None,
    replace_existing: bool = False,
    tenant_id: str = "public",
) -> int:
    """Parse, deduplicate, embed, and persist a GST legal PDF into Postgres and Qdrant."""
    get_settings()
    if not pdf_path.exists():
        raise FileNotFoundError(f"PDF not found: {pdf_path}")

    file_sha = compute_sha256(pdf_path)

    async with tenant_session(tenant_id) as session:
        existing = await session.scalar(
            select(LegalDocument).where(
                (LegalDocument.sha256 == file_sha) | (LegalDocument.doc_id == doc_id)
            )
        )
        if existing is not None:
            if not replace_existing:
                print(f"[SKIP] Already ingested sha256={file_sha[:12]} doc_id={existing.doc_id}")
                return 0
            await session.execute(delete(LegalDocument).where(LegalDocument.doc_id == doc_id))

    if replace_existing:
        qdrant_cleanup = QdrantHybridStore()
        await qdrant_cleanup.ensure_collection()
        try:
            await qdrant_cleanup.client.delete(
                collection_name=qdrant_cleanup.collection_name,
                points_selector=models.FilterSelector(
                    filter=models.Filter(
                        must=[
                            models.FieldCondition(
                                key="doc_id", match=models.MatchValue(value=doc_id)
                            )
                        ]
                    )
                ),
                wait=True,
            )
        finally:
            await qdrant_cleanup.close()

    chunker = LegalPDFChunker()
    chunks = chunker.chunk_pdf(
        pdf_path=pdf_path,
        doc_id=doc_id,
        doc_type=doc_type,
        act_or_rule=act_or_rule,
        version_num=1,
    )
    if not chunks:
        print(f"[WARN] Zero text chunks extracted from {pdf_path}")
        return 0

    embedder = get_embedder()
    texts = [f"{c.parent_heading}\n{c.section_or_rule}\n{c.clause_text}".strip() for c in chunks]
    print(f"[INFO] Embedding {len(texts)} clauses using {embedder.providers}...")
    dense_vecs, sparse_vecs = embedder.embed_documents(
        texts,
        progress_cb=lambda done, total: print(f"[EMBED] {done}/{total}", flush=True),
    )

    eff_from_int = date_to_int(effective_from, default=20170701)
    eff_to_int = date_to_int(effective_to, default=99991231)
    is_current = effective_to is None

    qdrant = QdrantHybridStore()
    await qdrant.ensure_collection()
    try:
        points: list[models.PointStruct] = []
        for chunk, dense, sparse in zip(chunks, dense_vecs, sparse_vecs, strict=True):
            points.append(
                models.PointStruct(
                    id=qdrant.point_id_for_chunk(chunk.chunk_id),
                    vector={
                        DENSE_VECTOR_NAME: dense,
                        SPARSE_VECTOR_NAME: models.SparseVector(
                            indices=sparse.indices,
                            values=sparse.values,
                        ),
                    },
                    payload={
                        "tenant_id": tenant_id,
                        "chunk_id": chunk.chunk_id,
                        "doc_id": doc_id,
                        "doc_type": chunk.doc_type,
                        "act_or_rule": chunk.act_or_rule,
                        "citation_key": chunk.citation_key,
                        "section_or_rule": chunk.section_or_rule,
                        "parent_heading": chunk.parent_heading,
                        "effective_from": eff_from_int,
                        "effective_to": eff_to_int,
                        "is_current": is_current,
                        "page_no": chunk.page_no,
                        "bboxes": [b.to_dict() for b in chunk.bboxes],
                        "text": chunk.clause_text,
                        "footnotes": chunk.footnotes,
                    },
                )
            )
        upsert_batch = 100
        for start in range(0, len(points), upsert_batch):
            await qdrant.upsert_chunks(points[start : start + upsert_batch])
    finally:
        await qdrant.close()

    async with tenant_session(tenant_id) as session:
        doc_row = LegalDocument(
            doc_id=doc_id,
            tenant_id=tenant_id,
            doc_type=doc_type,
            doc_number=doc_number,
            title=title,
            issue_date=issue_date,
            effective_date=effective_from,
            source_url=source_url,
            sha256=file_sha,
            local_pdf_path=str(pdf_path.resolve()),
            metadata_json={"chunk_count": len(chunks)},
        )
        session.add(doc_row)

        for chunk in chunks:
            session.add(
                ProvisionVersion(
                    tenant_id=tenant_id,
                    doc_id=doc_id,
                    act_or_rule=chunk.act_or_rule,
                    citation_key=chunk.citation_key,
                    section_or_rule=chunk.section_or_rule,
                    parent_heading=chunk.parent_heading,
                    version_num=1,
                    effective_from=effective_from,
                    effective_to=effective_to,
                    is_current=is_current,
                    status="active" if is_current else "amended",
                    chunk_id=chunk.chunk_id,
                    text_sha256=chunk.text_sha256,
                    page_no=chunk.page_no,
                    bbox_json=[b.to_dict() for b in chunk.bboxes],
                    clause_text=chunk.clause_text,
                    footnotes=chunk.footnotes,
                )
            )
        await session.commit()

    print(f"[OK] Ingested {len(chunks)} chunks for doc_id={doc_id}")
    return len(chunks)


def _cli() -> None:
    parser = argparse.ArgumentParser(description="Ingest a GST PDF into Postgres + Qdrant.")
    parser.add_argument("--pdf", type=Path, required=True, help="Path to PDF file")
    parser.add_argument("--doc-id", required=True, help="Canonical doc ID, e.g. cgst_act_2017")
    parser.add_argument(
        "--doc-type",
        required=True,
        choices=[
            "cgst_act",
            "igst_act",
            "cgst_rule",
            "igst_rule",
            "notification_ct",
            "notification_ctr",
            "circular",
            "aar",
        ],
    )
    parser.add_argument("--doc-number", required=True, help="Official act/rule/notification number")
    parser.add_argument("--title", required=True, help="Human-readable title")
    parser.add_argument(
        "--act-or-rule", required=True, help="e.g. CGST Act 2017 or CGST Rules 2017"
    )
    parser.add_argument("--effective-from", required=True, help="YYYY-MM-DD")
    parser.add_argument("--effective-to", default=None, help="Optional YYYY-MM-DD")
    parser.add_argument("--tenant-id", default="public", help="Tenant namespace")
    parser.add_argument(
        "--replace",
        action="store_true",
        help="Replace existing clauses for this doc_id before re-indexing",
    )
    args = parser.parse_args()

    eff_from = date.fromisoformat(args.effective_from)
    eff_to = date.fromisoformat(args.effective_to) if args.effective_to else None

    asyncio.run(
        ingest_pdf(
            pdf_path=args.pdf,
            doc_id=args.doc_id,
            doc_type=args.doc_type,
            doc_number=args.doc_number,
            title=args.title,
            act_or_rule=args.act_or_rule,
            effective_from=eff_from,
            effective_to=eff_to,
            replace_existing=args.replace,
            tenant_id=args.tenant_id,
        )
    )


if __name__ == "__main__":
    _cli()
