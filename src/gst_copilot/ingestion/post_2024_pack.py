"""Verified post-May 2024 CBIC & Finance Act (2024-2026) bitemporal GST amendment pack."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
from datetime import date

from redis.asyncio import Redis

from gst_copilot.config import get_settings
from gst_copilot.ingestion.cbic_sync import SupersedeResult, apply_provision_amendment
from gst_copilot.retrieval.semantic_cache import SemanticQueryCache


@dataclass(frozen=True, slots=True)
class AmendmentSpec:
    """Verified statutory/CBIC notification update applied after 01.05.2024."""

    new_doc_id: str
    doc_type: str
    doc_number: str
    title: str
    act_or_rule: str
    target_citation_key: str
    section_or_rule: str
    effective_from: date
    relation: str
    supersede_existing: bool
    notes: str
    clause_text: str


POST_MAY_2024_AMENDMENTS: tuple[AmendmentSpec, ...] = (
    AmendmentSpec(
        new_doc_id="notif_12_2024_ct_r142",
        doc_type="notification_ct",
        doc_number="Notification No. 12/2024-CT",
        title="CGST (Amendment) Rules, 2024 — Rule 142(2B) FORM GST DRC-03A & Rule 59 GSTR-1A",
        act_or_rule="CGST Rules 2017",
        target_citation_key="CGST_RULE_142",
        section_or_rule="Rule 142(2B): Adjustment of DRC-03 payments via FORM GST DRC-03A",
        effective_from=date(2024, 7, 10),
        relation="inserts",
        supersede_existing=False,
        notes=(
            "Inserted Rule 142(2B) & FORM GST DRC-03A via Notification No. 12/2024-CT (10.07.2024)"
        ),
        clause_text=(
            "Rule 142(2B) [Inserted vide Notification No. 12/2024-Central Tax dated 10.07.2024]: "
            "Where an amount has been paid through FORM GST DRC-03 instead of against the "
            "electronic liability register for an active demand order, the registered person may "
            "file an application in FORM GST DRC-03A electronically on the common portal to adjust "
            "the amount already paid via DRC-03 towards the demand order or statutory pre-deposit. "
            "Notification No. 12/2024-CT also introduced optional FORM GSTR-1A under Rule 59 and "
            "sub-rule (1B) to Rule 89 for IGST refunds on post-export upward price revisions."
        ),
    ),
    AmendmentSpec(
        new_doc_id="notif_17_2024_ct_s16_5",
        doc_type="notification_ct",
        doc_number="Finance (No. 2) Act, 2024 / Notif. 17/2024-CT",
        title="Section 16(5) Retrospective ITC Window for FY 2017-18 to FY 2020-21",
        act_or_rule="CGST Act 2017",
        target_citation_key="CGST_SEC_16",
        section_or_rule="Section 16(5): Extended ITC time limit for FY 2017-18 to 2020-21",
        effective_from=date(2024, 9, 27),
        relation="inserts",
        supersede_existing=False,
        notes=(
            "Inserted retrospectively w.e.f. 01.07.2017 by Sec. 118 of Finance (No. 2) Act, 2024 "
            "via Notification No. 17/2024-CT dated 27.09.2024"
        ),
        clause_text=(
            "Section 16(5) [Inserted retrospectively w.e.f. 01.07.2017 vide Finance (No. 2) Act, "
            "2024 and Notification No. 17/2024-CT dated 27.09.2024]: Notwithstanding anything "
            "contained in sub-section (4), in respect of an invoice or debit note for supply of "
            "goods or services or both pertaining to the Financial Years 2017-18, 2018-19, "
            "2019-20 and 2020-21, the registered person shall be entitled to take input tax credit "
            "in any return under section 39 which is filed up to the thirtieth day of November, "
            "2021."
        ),
    ),
    AmendmentSpec(
        new_doc_id="notif_17_2024_ct_s74a",
        doc_type="notification_ct",
        doc_number="Finance (No. 2) Act, 2024 / Notif. 17/2024-CT",
        title="Section 74A — Unified Determination of Tax for FY 2024-25 Onwards",
        act_or_rule="CGST Act 2017",
        target_citation_key="CGST_SEC_74A",
        section_or_rule=(
            "Section 74A: Unified determination of tax not paid, short paid or erroneously refunded"
        ),
        effective_from=date(2024, 11, 1),
        relation="inserts",
        supersede_existing=True,
        notes="Enforced w.e.f. 01.11.2024 via Notification No. 17/2024-CT for FY 2024-25 onwards",
        clause_text=(
            "Section 74A [Applicable from Financial Year 2024-25 onwards; enforced w.e.f. "
            "01.11.2024 vide Notification No. 17/2024-CT dated 27.09.2024]: Unifies the time "
            "limit for issuing show cause notices and demand orders for both non-fraud and fraud "
            "cases. Under Section 74A(2), the proper officer shall issue the notice within "
            "forty-two months from the due date for furnishing of annual return for the financial "
            "year to which the tax not paid, short paid, or input tax credit wrongly availed or "
            "utilised relates, or within forty-two months from the date of erroneous refund. "
            "Legacy Sections 73 and 74 remain applicable only to historical demands up to FY "
            "2023-24."
        ),
    ),
    AmendmentSpec(
        new_doc_id="notif_17_2024_ct_s128a",
        doc_type="notification_ct",
        doc_number="Finance (No. 2) Act, 2024 / Notif. 17/2024-CT & 21/2024-CT",
        title="Section 128A — Conditional Waiver of Interest and Penalty (GST Amnesty)",
        act_or_rule="CGST Act 2017",
        target_citation_key="CGST_SEC_128A",
        section_or_rule="Section 128A: Waiver of interest or penalty for FY 2017-18 to 2019-20",
        effective_from=date(2024, 11, 1),
        relation="inserts",
        supersede_existing=True,
        notes=(
            "Enforced w.e.f. 01.11.2024 via Notification No. 17/2024-CT; payment cutoff "
            "31.03.2025 appointed via Notification No. 21/2024-CT dated 08.10.2024"
        ),
        clause_text=(
            "Section 128A [Enforced w.e.f. 01.11.2024; Notification No. 21/2024-CT dated "
            "08.10.2024]: Provides a conditional waiver of interest and penalty on non-fraud tax "
            "demands issued under Section 73 pertaining to Financial Years 2017-18, 2018-19, and "
            "2019-20. The taxpayer must pay the full disputed tax amount demanded in the notice, "
            "statement, or order on or before the notified cut-off date of March 31, 2025. Upon "
            "full payment of tax, associated interest and penalties are waived. Does not apply "
            "to erroneous refunds or fraud cases under Section 74."
        ),
    ),
    AmendmentSpec(
        new_doc_id="notif_20_2024_ct_r164",
        doc_type="notification_ct",
        doc_number="Notification No. 20/2024-CT",
        title="Rule 164 — Procedure for Closure of Proceedings under Section 128A Amnesty",
        act_or_rule="CGST Rules 2017",
        target_citation_key="CGST_RULE_164",
        section_or_rule="Rule 164: Procedure and forms for Section 128A waiver (SPL-01 to SPL-07)",
        effective_from=date(2024, 11, 1),
        relation="inserts",
        supersede_existing=True,
        notes="Inserted w.e.f. 01.11.2024 via Notification No. 20/2024-CT dated 08.10.2024",
        clause_text=(
            "Rule 164 [Inserted w.e.f. 01.11.2024 vide Notification No. 20/2024-Central Tax "
            "dated 08.10.2024]: Prescribes the procedure, conditions, and application forms "
            "(FORM GST SPL-01 through FORM GST SPL-07) for claiming conditional waiver of "
            "interest and penalty under Section 128A for Section 73 demands covering FY 2017-18 "
            "to FY 2019-20."
        ),
    ),
    AmendmentSpec(
        new_doc_id="notif_20_2024_ct_r47a",
        doc_type="notification_ct",
        doc_number="Notification No. 20/2024-CT",
        title="Rule 47A — 30-Day Time Limit for Self-Invoicing under RCM",
        act_or_rule="CGST Rules 2017",
        target_citation_key="CGST_RULE_47A",
        section_or_rule="Rule 47A: Time limit for issuing tax invoice under Reverse Charge",
        effective_from=date(2024, 11, 1),
        relation="inserts",
        supersede_existing=True,
        notes="Inserted via Notification No. 20/2024-CT dated 08.10.2024 (w.e.f. 01.11.2024)",
        clause_text=(
            "Rule 47A [Inserted vide Notification No. 20/2024-Central Tax dated 08.10.2024, "
            "effective 01.11.2024]: Notwithstanding anything contained in rule 47, where an "
            "invoice referred to in clause (f) of sub-section (3) of section 31 is required to "
            "be issued by a registered recipient liable to pay tax under reverse charge (RCM) "
            "on supplies received from an unregistered person, the invoice shall be issued within "
            "a period of thirty days from the date of receipt of the said supply of goods or "
            "services, or both."
        ),
    ),
    AmendmentSpec(
        new_doc_id="notif_isd_2025_04_s20",
        doc_type="notification_ct",
        doc_number="Finance Act ISD Mandate (w.e.f. 01.04.2025)",
        title="Section 20 — Mandatory Input Service Distributor (ISD) Distribution incl. RCM",
        act_or_rule="CGST Act 2017",
        target_citation_key="CGST_SEC_20",
        section_or_rule=(
            "Section 20: Mandatory manner of distribution of credit by Input Service Distributor"
        ),
        effective_from=date(2025, 4, 1),
        relation="amends",
        supersede_existing=True,
        notes=(
            "Supersedes optional ISD regime prior to 31.03.2025; mandatory w.e.f. 01.04.2025 "
            "for common third-party input services including RCM/IGST-RCM"
        ),
        clause_text=(
            "Section 20 [Amended and made mandatory w.e.f. 01.04.2025]: Any office of the "
            "supplier of goods or services or both which receives tax invoices towards the "
            "receipt of common input services for or on behalf of distinct persons (branches or "
            "units under the same PAN), including services on which tax is payable under reverse "
            "charge mechanism (RCM and IGST-RCM), MUST compulsorily obtain separate Input "
            "Service Distributor (ISD) registration (no turnover threshold) and distribute the "
            "credit by filing monthly FORM GSTR-6 returns. Optional cross-charging of third-party "
            "common vendor invoices is superseded from April 1, 2025."
        ),
    ),
    AmendmentSpec(
        new_doc_id="notif_16_2025_ct_s38",
        doc_type="notification_ct",
        doc_number="Notification No. 16/2025-CT",
        title="Section 38 — IMS-Linked Communication of Details of Inward Supplies and ITC",
        act_or_rule="CGST Act 2017",
        target_citation_key="CGST_SEC_38",
        section_or_rule=(
            "Section 38: Communication of details of inward supplies and IMS-governed ITC"
        ),
        effective_from=date(2025, 10, 1),
        relation="amends",
        supersede_existing=True,
        notes=(
            "Substituted via Notification No. 16/2025-CT tying eligible ITC to Invoice Management "
            "System (IMS) actions; mandatory for regular GSTR-3B filers from 01.04.2026"
        ),
        clause_text=(
            "Section 38 [Substituted vide Notification No. 16/2025-Central Tax; Invoice "
            "Management System (IMS) mandatory for all regular GSTR-3B filers from 01.04.2026]: "
            "Ties eligible input tax credit strictly to auto-generated GSTR-2B and recipient "
            "actions in the Invoice Management System (IMS) on the common portal (Accept, "
            "Reject, or Pending). If a recipient takes no action on an invoice in IMS, it is "
            "deemed accepted upon period closure and flows into GSTR-2B. Claiming ITC outside "
            "IMS/GSTR-2B bounds triggers automated mismatch intimations (DRC-01C)."
        ),
    ),
    AmendmentSpec(
        new_doc_id="notif_18_2025_ct_r67b",
        doc_type="notification_ct",
        doc_number="Notification No. 18/2025-CT",
        title="Rule 67B — Output Liability Impact for Credit Notes Rejected in IMS",
        act_or_rule="CGST Rules 2017",
        target_citation_key="CGST_RULE_67B",
        section_or_rule="Rule 67B: IMS credit note rejection and output tax liability adjustment",
        effective_from=date(2025, 10, 15),
        relation="inserts",
        supersede_existing=True,
        notes="Inserted via Notification No. 18/2025-CT for IMS credit-note flow synchronization",
        clause_text=(
            "Rule 67B [Inserted vide Notification No. 18/2025-Central Tax]: Governs supplier "
            "output tax liability adjustments and portal synchronization when credit notes are "
            "rejected or kept pending by the recipient in the Invoice Management System (IMS)."
        ),
    ),
)


async def apply_post_2024_pack() -> list[SupersedeResult]:
    """Idempotently apply all verified 2024-2026 CBIC/Finance Act updates."""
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
        for spec in POST_MAY_2024_AMENDMENTS:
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


if __name__ == "__main__":
    applied = asyncio.run(apply_post_2024_pack())
    for item in applied:
        print(
            f"[OK] {item.target_citation_key} v{item.version_num} "
            f"(wef {item.effective_from}, superseded={item.superseded_count}) -> "
            f"{item.new_chunk_id}"
        )
