"""Unit tests for CBIC portal watcher, PDF metadata parser, and HITL citation feedback."""

from __future__ import annotations

import uuid
from contextlib import asynccontextmanager
from datetime import UTC, date, datetime
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pymupdf
from fastapi.testclient import TestClient

from gst_copilot.api.main import app
from gst_copilot.auth.tenant import create_access_token
from gst_copilot.db.models import CbicSyncItem, CitationFeedback
from gst_copilot.ingestion.cbic_watcher import (
    discover_portal_pdfs,
    parse_notification_metadata,
    run_cbic_watch,
)


def _make_sample_pdf_bytes(text: str) -> bytes:
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text((72, 72), text, fontsize=10)
    data = doc.tobytes()
    doc.close()
    return data


def test_parse_notification_metadata_extracts_number_date_and_citations() -> None:
    sample_text = (
        "Government of India\n"
        "Notification No. 18/2025-Central Tax dated 20.03.2025\n"
        "In exercise of powers under Section 16 and Rule 88D of the CGST Rules, 2017, "
        "the amendment shall come into force w.e.f. 01.04.2025."
    )
    meta = parse_notification_metadata(sample_text, filename_hint="notif_18_2025.pdf")
    assert meta.doc_type == "notification_ct"
    assert "18/2025-Central Tax" in meta.doc_number
    assert meta.effective_date == date(2025, 4, 1)
    assert "CGST_SEC_16" in meta.target_citations
    assert "CGST_RULE_88D" in meta.target_citations


async def test_discover_portal_pdfs_resolves_relative_links_and_filters_vacancies() -> None:
    html = (
        "<html><body>"
        "<a href='/sites/default/files/2026-10/circular_238_gst.pdf'>Circular 238</a>"
        "<a href='/sites/default/files/2026-10/vacancy_circular_staff.pdf'>Vacancy</a>"
        "</body></html>"
    )

    def _handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, text=html, request=request)

    transport = httpx.MockTransport(_handler)
    async with httpx.AsyncClient(transport=transport) as client:
        items = await discover_portal_pdfs(
            pages=(("gstcouncil_test", "https://gstcouncil.gov.in/en/circularsadvisory"),),
            limit=10,
            client=client,
        )

    assert len(items) == 1
    assert (
        items[0].source_url
        == "https://gstcouncil.gov.in/sites/default/files/2026-10/circular_238_gst.pdf"
    )
    assert items[0].filename == "circular_238_gst.pdf"


async def test_run_cbic_watch_ingests_new_pdf_and_links_amendment_edges(tmp_path: Path) -> None:
    pdf_bytes = _make_sample_pdf_bytes(
        "Circular No. 240/34/2025-GST dated 10.05.2025 clarifying Section 74A "
        "and Rule 164 w.e.f. 01.06.2025."
    )

    def _handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith(".pdf"):
            return httpx.Response(200, content=pdf_bytes, request=request)
        return httpx.Response(
            200,
            text="<a href='/circular_240.pdf'>Circular 240</a>",
            request=request,
        )

    added_rows: list[object] = []

    class FakeSession:
        def __init__(self, scalar_seq: list[object]) -> None:
            self._seq = list(scalar_seq)

        async def scalar(self, *_args: object, **_kwargs: object) -> object:
            return self._seq.pop(0) if self._seq else None

        def add(self, obj: object) -> None:
            added_rows.append(obj)

    # Call sequence: 1) sync+doc checks -> 2) doc_exists -> 3) _record_sync_outcome
    seq_iter = iter([[None, None], ["watch_circular_240"], [None]])

    @asynccontextmanager
    async def _fake_tenant_session(_tenant_id: str = "public"):
        yield FakeSession(next(seq_iter))

    transport = httpx.MockTransport(_handler)
    async with httpx.AsyncClient(transport=transport) as client:
        with (
            patch("gst_copilot.ingestion.cbic_watcher.tenant_session", _fake_tenant_session),
            patch(
                "gst_copilot.ingestion.cbic_watcher.ingest_pdf", new=AsyncMock(return_value=2)
            ),
            patch(
                "gst_copilot.ingestion.cbic_watcher.discover_portal_pdfs",
                new=AsyncMock(
                    return_value=[
                        type(
                            "Cand",
                            (),
                            {
                                "source_portal": "gstcouncil_test",
                                "source_url": "https://gstcouncil.gov.in/circular_240.pdf",
                                "filename": "circular_240.pdf",
                            },
                        )()
                    ]
                ),
            ),
        ):
            summary = await run_cbic_watch(
                limit=5,
                auto_ingest=True,
                scan_portals=True,
                watch_dir=tmp_path,
                http_client=client,
            )

    assert summary["ingested_count"] == 1
    assert summary["items"][0]["chunks_indexed"] == 2
    assert "CGST_SEC_74A" in summary["items"][0]["target_citations"]
    assert any(isinstance(r, CbicSyncItem) and r.status == "ingested" for r in added_rows)


def test_feedback_and_sync_endpoints() -> None:
    fid = uuid.uuid4()
    sync_id = uuid.uuid4()
    now = datetime.now(tz=UTC)

    fb_row = CitationFeedback(
        feedback_id=fid,
        tenant_id="firm_sharma_ca",
        query_text="Rule 86B",
        chunk_id="cgst_rule_86b_0001",
        citation_label="Rule 86B",
        reason="outdated_law",
        notes="Check proviso",
        status="open",
        reviewed_by=None,
        created_at=now,
        updated_at=now,
    )
    sync_row = CbicSyncItem(
        sync_id=sync_id,
        source_url="https://gstcouncil.gov.in/circular_240.pdf",
        source_portal="gstcouncil_circulars",
        doc_id="watch_circ_240",
        doc_number="Circular No. 240/34/2025-GST",
        title="Circular 240",
        effective_date=date(2025, 6, 1),
        target_citations=["CGST_SEC_74A"],
        sha256="a" * 64,
        local_pdf_path="",
        chunks_indexed=2,
        status="ingested",
        error_message="",
        discovered_at=now,
    )

    class FakeSession:
        def __init__(self, mode: str) -> None:
            self.mode = mode

        def add(self, obj: CitationFeedback) -> None:
            obj.feedback_id = fid

        async def flush(self) -> None:
            return None

        async def scalar(self, *_args: object, **_kwargs: object) -> object:
            return fb_row

        async def scalars(self, *_args: object, **_kwargs: object) -> MagicMock:
            res = MagicMock()
            res.all.return_value = [sync_row] if self.mode == "sync" else [fb_row]
            return res

    session_mode = {"value": "fb"}

    @asynccontextmanager
    async def _fake_tenant_session(_tenant_id: str = "public"):
        yield FakeSession(session_mode["value"])

    token = create_access_token("firm_sharma_ca", subject="ca-partner")
    headers = {"Authorization": f"Bearer {token}"}

    with TestClient(app) as client:
        with patch("gst_copilot.api.main.tenant_session", _fake_tenant_session):
            post_res = client.post(
                "/feedback/citation",
                json={
                    "query_text": "Rule 86B",
                    "chunk_id": "cgst_rule_86b_0001",
                    "citation_label": "Rule 86B",
                    "reason": "outdated_law",
                    "notes": "Check proviso",
                },
                headers=headers,
            )
            assert post_res.status_code == 200
            assert post_res.json()["feedback_id"] == str(fid)

            list_res = client.get("/feedback/citation", headers=headers)
            assert list_res.status_code == 200
            assert list_res.json()["count"] == 1

            patch_res = client.patch(
                f"/feedback/citation/{fid}",
                json={"status": "resolved"},
                headers=headers,
            )
            assert patch_res.status_code == 200
            assert patch_res.json()["review_status"] == "resolved"
            assert patch_res.json()["reviewed_by"] == "ca-partner"

            session_mode["value"] = "sync"
            sync_list = client.get("/sync/cbic", headers=headers)
            assert sync_list.status_code == 200
            assert sync_list.json()["items"][0]["doc_number"] == "Circular No. 240/34/2025-GST"

        with patch(
            "gst_copilot.api.main.run_cbic_watch",
            new=AsyncMock(return_value={"scanned_count": 1, "ingested_count": 1, "items": []}),
        ):
            sync_run = client.post(
                "/sync/cbic/run",
                json={"limit": 3, "auto_ingest": True, "scan_portals": True},
                headers=headers,
            )
            assert sync_run.status_code == 200
            assert sync_run.json()["ingested_count"] == 1
