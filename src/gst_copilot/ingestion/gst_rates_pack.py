"""GST Rate & RCM notification table extractor (pdfplumber) and verified SAC/RCM starter pack."""

from __future__ import annotations

import argparse
import asyncio
from datetime import date
from pathlib import Path

import pdfplumber
from redis.asyncio import Redis

from gst_copilot.config import get_settings
from gst_copilot.ingestion.cbic_sync import SupersedeResult, apply_provision_amendment
from gst_copilot.ingestion.post_2024_pack import AmendmentSpec
from gst_copilot.retrieval.semantic_cache import SemanticQueryCache

CORE_RATE_AND_RCM_SPECS: tuple[AmendmentSpec, ...] = (
    AmendmentSpec(
        new_doc_id="notif_11_2017_ctr_sac_998314",
        doc_type="notification_ctr",
        doc_number="Notification No. 11/2017-CT(Rate)",
        title="GST Rate Schedule — IT Software Design & Development Services (SAC 998314)",
        act_or_rule="CGST Rate Notification 11/2017",
        target_citation_key="GST_SAC_998314",
        section_or_rule="SAC 998314 (Heading 9983): Information Technology Software Services (18%)",
        effective_from=date(2017, 7, 1),
        relation="inserts",
        supersede_existing=True,
        notes="Notification No. 11/2017-Central Tax (Rate) Heading 9983 / SAC 998314",
        clause_text=(
            "Notification No. 11/2017-Central Tax (Rate) — Heading 9983 / SAC 998314 "
            "(Information technology design and development services, custom software "
            "development, web and application development): Standard GST rate is 18% "
            "(9% CGST + 9% SGST, or 18% IGST) under forward charge when supplied by a "
            "registered supplier."
        ),
    ),
    AmendmentSpec(
        new_doc_id="notif_11_2017_ctr_sac_9954",
        doc_type="notification_ctr",
        doc_number="Notification No. 11/2017-CT(Rate)",
        title="GST Rate Schedule — Works Contract Services (SAC 9954)",
        act_or_rule="CGST Rate Notification 11/2017",
        target_citation_key="GST_SAC_9954",
        section_or_rule="SAC 9954: Works Contract and Construction Services (18% standard)",
        effective_from=date(2017, 7, 1),
        relation="inserts",
        supersede_existing=True,
        notes="Notification No. 11/2017-Central Tax (Rate) Heading 9954",
        clause_text=(
            "Notification No. 11/2017-Central Tax (Rate) — Heading 9954 (Works Contract and "
            "Construction Services): General standard GST rate is 18% (9% CGST + 9% SGST), "
            "subject to concessional rates (such as 12%, 5%, or 1%) for specified affordable "
            "housing or government composite works contracts under applicable conditions."
        ),
    ),
    AmendmentSpec(
        new_doc_id="notif_11_2017_ctr_sac_9963",
        doc_type="notification_ctr",
        doc_number="Notification No. 11/2017-CT(Rate) r/w 46/2017-CT(Rate)",
        title="GST Rate Schedule — Standalone Restaurant Services (SAC 9963 / 996331)",
        act_or_rule="CGST Rate Notification 11/2017",
        target_citation_key="GST_SAC_9963",
        section_or_rule="SAC 9963 / 996331: Restaurant Services (5% without ITC)",
        effective_from=date(2017, 11, 15),
        relation="amends",
        supersede_existing=True,
        notes="Notification No. 46/2017-CT(Rate) amending Notification No. 11/2017-CT(Rate)",
        clause_text=(
            "Notification No. 11/2017-Central Tax (Rate) as amended by Notification No. "
            "46/2017-CT(Rate) — Heading 9963 / SAC 996331 (Restaurant, cafe, takeaway, and "
            "eating facility services): Standalone restaurants attract 5% GST (2.5% CGST + "
            "2.5% SGST) WITHOUT Input Tax Credit (ITC), except specified hotel-attached "
            "restaurants subject to higher-rate ITC conditions."
        ),
    ),
    AmendmentSpec(
        new_doc_id="notif_13_2017_ctr_rcm_gta",
        doc_type="notification_ctr",
        doc_number="Notification No. 13/2017-CT(Rate) Sl. No. 1",
        title="RCM Schedule — Goods Transport Agency (GTA) Services (SAC 9965)",
        act_or_rule="CGST RCM Notification 13/2017",
        target_citation_key="GST_RCM_GTA",
        section_or_rule="Notif. 13/2017-CT(R) Sl. No. 1 (SAC 9965): GTA Reverse Charge",
        effective_from=date(2017, 7, 1),
        relation="inserts",
        supersede_existing=True,
        notes="Section 9(3) RCM on Goods Transport Agency (GTA) services under SAC 9965",
        clause_text=(
            "Notification No. 13/2017-Central Tax (Rate), Sl. No. 1 (SAC 9965 — Goods "
            "Transport Agency): Supply of services by a GTA in respect of transportation of "
            "goods by road to specified recipients (factory, society, co-operative, registered "
            "GST person, body corporate, partnership firm/LLP, or casual taxable person) is "
            "taxable under Reverse Charge Mechanism (RCM) at 5% when the GTA has NOT opted "
            "for forward charge (5% without ITC or 12% with ITC via Annexure V declaration)."
        ),
    ),
    AmendmentSpec(
        new_doc_id="notif_13_2017_ctr_rcm_legal",
        doc_type="notification_ctr",
        doc_number="Notification No. 13/2017-CT(Rate) Sl. No. 2",
        title="RCM Schedule — Legal Services by Advocate / Firm of Advocates (SAC 9982)",
        act_or_rule="CGST RCM Notification 13/2017",
        target_citation_key="GST_RCM_LEGAL",
        section_or_rule="Notif. 13/2017-CT(R) Sl. No. 2 (SAC 9982): Advocate Legal Services RCM",
        effective_from=date(2017, 7, 1),
        relation="inserts",
        supersede_existing=True,
        notes="Section 9(3) RCM on legal services supplied by individual/senior advocate or firm",
        clause_text=(
            "Notification No. 13/2017-Central Tax (Rate), Sl. No. 2 (Heading 9982 — Legal "
            "Services): Services supplied by an individual advocate (including a senior "
            "advocate) or a firm of advocates by way of legal services, directly or "
            "indirectly, to any business entity located in the taxable territory attract GST "
            "at 18% under Reverse Charge Mechanism (RCM) payable by the recipient business "
            "entity. Non-business services to individuals are outside this RCM entry."
        ),
    ),
    AmendmentSpec(
        new_doc_id="notif_05_2022_ctr_rcm_res_rent",
        doc_type="notification_ctr",
        doc_number="Notification No. 05/2022-CT(Rate) inserting Sl. No. 5AA in 13/2017",
        title="RCM Schedule — Renting of Residential Dwelling to Registered Person (Sl. No. 5AA)",
        act_or_rule="CGST RCM Notification 13/2017",
        target_citation_key="GST_RCM_RESIDENTIAL",
        section_or_rule=(
            "Notif. 13/2017-CT(R) Sl. No. 5AA (SAC 9972/9963): Renting Residential Dwelling RCM"
        ),
        effective_from=date(2022, 7, 18),
        relation="inserts",
        supersede_existing=True,
        notes="Inserted Sl. No. 5AA w.e.f. 18.07.2022 via Notification No. 05/2022-CT(Rate)",
        clause_text=(
            "Notification No. 13/2017-Central Tax (Rate), Sl. No. 5AA [Inserted w.e.f. "
            "18.07.2022 vide Notification No. 05/2022-CT(Rate)]: Service by way of renting of "
            "a residential dwelling by any person to a registered person attracts 18% GST "
            "under Reverse Charge Mechanism (RCM) payable by the registered recipient when "
            "used for business/corporate purposes (excluding situations where a registered "
            "proprietor rents strictly in a personal capacity for own residence)."
        ),
    ),
)


def extract_rate_rows_from_pdf(pdf_path: Path) -> list[str]:
    """Extract structured HSN/SAC rows from tabular CBIC Rate Notification PDFs via pdfplumber."""
    rows_out: list[str] = []
    with pdfplumber.open(pdf_path) as pdf:
        for page_idx, page in enumerate(pdf.pages, start=1):
            tables = page.extract_tables() or []
            for table in tables:
                for row in table:
                    cleaned = [
                        " ".join((cell or "").split()) for cell in row if (cell or "").strip()
                    ]
                    if len(cleaned) >= 2:
                        rows_out.append(f"[Page {page_idx}] " + " | ".join(cleaned))
    return rows_out


async def apply_core_rate_pack() -> list[SupersedeResult]:
    """Idempotently index core verified GST Rate (11/2017-CTR) and RCM (13/2017-CTR) entries."""
    settings = get_settings()
    redis_client: Redis | None = None
    sem_cache: SemanticQueryCache | None = None
    try:
        redis_client = Redis.from_url(settings.redis_url, decode_responses=True)
        await redis_client.ping()
        sem_cache = SemanticQueryCache(redis_client=redis_client)
    except Exception:
        redis_client = None
        sem_cache = None

    results: list[SupersedeResult] = []
    try:
        for spec in CORE_RATE_AND_RCM_SPECS:
            res = await apply_provision_amendment(
                new_doc_id=spec.new_doc_id,
                doc_type=spec.doc_type,
                doc_number=spec.doc_number,
                title=spec.title,
                act_or_rule=spec.act_or_rule,
                target_citation_key=spec.target_citation_key,
                section_or_rule=spec.section_or_rule,
                effective_from=spec.effective_from,
                new_clause_text=spec.clause_text,
                relation=spec.relation,
                notes=spec.notes,
                supersede_existing=spec.supersede_existing,
                redis_cache=sem_cache,
            )
            results.append(res)
    finally:
        if redis_client is not None:
            await redis_client.aclose()
    return results


def _cli() -> None:
    parser = argparse.ArgumentParser(description="Ingest GST Rate / RCM pack or inspect rate PDF.")
    parser.add_argument("--pdf", type=Path, default=None, help="Optional tabular CBIC rate PDF")
    args = parser.parse_args()
    if args.pdf is not None:
        rows = extract_rate_rows_from_pdf(args.pdf)
        print(f"Extracted {len(rows)} rate table rows from {args.pdf}")
        for r in rows[:15]:
            print(" ", r)
        return
    applied = asyncio.run(apply_core_rate_pack())
    for item in applied:
        print(f"[OK] {item.target_citation_key} (wef {item.effective_from}) -> {item.new_chunk_id}")


if __name__ == "__main__":
    _cli()
