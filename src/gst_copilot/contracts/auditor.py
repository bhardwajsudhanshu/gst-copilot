"""Deterministic Indian B2B Vendor Contract GST & Commercial Compliance Auditor."""

from __future__ import annotations

import asyncio
import re
import time
from dataclasses import dataclass, field
from io import BytesIO

from docx import Document

from gst_copilot.notices.analyzer import extract_text_from_pdf_bytes
from gst_copilot.retrieval.search import GSTHybridSearcher, RetrievedClause

HSN_SAC_RE = re.compile(r"\b(?:HSN|SAC)\b", re.IGNORECASE)
GSTR_16_RE = re.compile(
    r"\b(?:16\s*\(\s*2\s*\)\s*\(\s*aa\s*\)|GSTR-?1|GSTR-?2B|GSTR-?3B|IMS|input\s+tax\s+credit\s+indemn)",
    re.IGNORECASE,
)
EINVOICE_RE = re.compile(
    r"\b(?:e-?invoic\w*|IRN|Rule\s*48\s*\(\s*4\s*\)|QR\s*code)\b", re.IGNORECASE
)
RCM_TRIGGER_RE = re.compile(
    r"\b(?:GTA|goods\s+transport|freight|advocate|legal\s+counsel|residential\s+dwelling|"
    r"sponsorship|director\s+sitting)\b",
    re.IGNORECASE,
)
RCM_MENTION_RE = re.compile(r"\b(?:reverse\s+charge|RCM|9\s*\(\s*3\s*\)|13/2017)\b", re.IGNORECASE)
ISD_TRIGGER_RE = re.compile(
    r"\b(?:multi-?branch|distinct\s+person|pan-?india|branch\s+office|common\s+service)\b",
    re.IGNORECASE,
)
ARBITRATION_RE = re.compile(r"\b(?:arbitration|arbitrator|dispute\s+resolution)\b", re.IGNORECASE)
SEAT_INDIA_RE = re.compile(
    r"\b(?:seat\s+of\s+arbitration|arbitration\s+and\s+conciliation\s+act|laws\s+of\s+india|"
    r"mumbai|delhi|bengaluru|chennai|hyderabad|kolkata)\b",
    re.IGNORECASE,
)
STAMP_DUTY_RE = re.compile(r"\b(?:stamp\s+duty|stamped|indian\s+stamp\s+act)\b", re.IGNORECASE)
ALL_INCLUSIVE_RE = re.compile(
    r"\b(?:inclusive\s+of\s+all\s+taxes|all-?inclusive\s+fee)\b", re.IGNORECASE
)


@dataclass(slots=True)
class ContractFinding:
    """Risk assessment item and Word-ready fallback clause for an Indian commercial contract."""

    code: str
    title: str
    severity: str  # "high" | "medium" | "ok"
    citation_key: str
    finding: str
    fallback_clause: str


@dataclass(slots=True)
class ContractAuditMetadata:
    """Structured GST & commercial audit metadata derived deterministically."""

    contract_type: str
    risk_score: int
    detected_topics: list[str] = field(default_factory=list)
    findings: list[ContractFinding] = field(default_factory=list)
    retrieval_queries: list[str] = field(default_factory=list)


def extract_text_from_contract_bytes(raw_bytes: bytes, filename: str) -> str:
    """Extract contract text cleanly from .docx, .pdf, or plain text uploads."""
    lower = filename.lower().strip()
    if lower.endswith(".pdf"):
        return extract_text_from_pdf_bytes(raw_bytes)
    if lower.endswith(".docx"):
        doc = Document(BytesIO(raw_bytes))
        parts: list[str] = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
        for table in doc.tables:
            for row in table.rows:
                row_txt = " | ".join(c.text.strip() for c in row.cells if c.text.strip())
                if row_txt:
                    parts.append(row_txt)
        return "\n".join(parts).strip()
    if lower.endswith((".txt", ".md")):
        return raw_bytes.decode("utf-8", errors="ignore").strip()
    raise ValueError("Unsupported contract file format. Upload .docx, .pdf, or .txt.")


def _infer_contract_type(text: str) -> str:
    low = text.lower()
    if any(k in low for k in ("software", "saas", "master services", "consulting", "9983")):
        return "Vendor MSA / IT Services Agreement"
    if any(k in low for k in ("transport", "freight", "gta", "logistics")):
        return "Logistics / GTA Services Agreement"
    if any(k in low for k in ("lease", "rent", "premises", "dwelling")):
        return "Commercial / Residential Lease Agreement"
    if any(k in low for k in ("supply of goods", "purchase order", "hsn")):
        return "Goods Supply / Purchase Agreement"
    return "Commercial Vendor Contract"


def audit_contract_structure(redacted_text: str) -> ContractAuditMetadata:
    """Run deterministic Indian GST & commercial contract compliance checks."""
    contract_type = _infer_contract_type(redacted_text)
    findings: list[ContractFinding] = []
    topics: list[str] = []
    queries: list[str] = ["Section 16(2)(aa) GSTR-2B input tax credit conditions"]

    # 1. Section 16(2)(aa) + GSTR-2B + IMS ITC Indemnity
    if GSTR_16_RE.search(redacted_text):
        topics.append("ITC Indemnity Present")
        findings.append(
            ContractFinding(
                code="ITC_INDEMNITY_16_2_AA",
                title="Section 16(2)(aa) / GSTR-2B ITC Indemnity Covered",
                severity="ok",
                citation_key="CGST_SEC_16",
                finding=(
                    "Contract references GSTR-1/2B, IMS, or ITC protection. Verify that vendor "
                    "non-compliance triggers explicit tax+interest indemnity and holdback rights."
                ),
                fallback_clause=(
                    "Vendor shall timely upload all tax invoices in FORM GSTR-1 / IFF and remit "
                    "applicable GST in FORM GSTR-3B so the credit reflects in Recipient's GSTR-2B "
                    "and IMS under Section 16(2)(aa) read with Section 38 of the CGST Act, 2017. "
                    "Any ITC disallowance, interest, or penalty attributable to Vendor default "
                    "shall be indemnified and recovered from pending dues."
                ),
            )
        )
    else:
        topics.append("Missing 16(2)(aa) ITC Indemnity")
        findings.append(
            ContractFinding(
                code="ITC_INDEMNITY_16_2_AA",
                title="Missing Section 16(2)(aa) & GSTR-2B ITC Indemnity Clause",
                severity="high",
                citation_key="CGST_SEC_16",
                finding=(
                    "Contract lacks mandatory vendor GSTR-1/2B reflection and ITC indemnity terms. "
                    "Under Section 16(2)(aa), buyer loses Input Tax Credit completely if supplier "
                    "fails to report invoices in GSTR-1."
                ),
                fallback_clause=(
                    "GST Compliance & ITC Indemnity (Section 16(2)(aa)): Supplier undertakes to "
                    "issue valid tax invoices, file FORM GSTR-1 / IFF within statutory timelines, "
                    "and discharge GST via GSTR-3B so Recipient can validly claim ITC in GSTR-2B / "
                    "IMS. Recipient reserves the right to withhold GST components until GSTR-2B "
                    "reflection and recover any reversed ITC with Section 50 interest."
                ),
            )
        )

    # 2. HSN / SAC & Inclusive vs Exclusive GST Clarity
    has_hsn = bool(HSN_SAC_RE.search(redacted_text))
    has_all_incl = bool(ALL_INCLUSIVE_RE.search(redacted_text))
    if not has_hsn or has_all_incl:
        topics.append("HSN/SAC or Tax-Exclusive Risk")
        queries.append("SAC 998314 software rate Notification 11/2017-CTR")
        findings.append(
            ContractFinding(
                code="HSN_SAC_RATE_CLARITY",
                title="Ambiguous GST Pricing or Missing 6-Digit HSN/SAC Code",
                severity="high" if has_all_incl else "medium",
                citation_key="GST_SAC_998314",
                finding=(
                    "Detected 'inclusive of all taxes' language or missing HSN/SAC classification. "
                    "Rate changes or classification audits can erode vendor margin or cause "
                    "disputes under Notification No. 11/2017-CT(Rate)."
                ),
                fallback_clause=(
                    "Taxes & Classification: All consideration is exclusive of applicable GST. "
                    "Supplier shall quote the appropriate 6-digit HSN / SAC code (e.g., SAC 998314 "
                    "at 18% GST under Notification No. 11/2017-CT(Rate)) on every invoice, and "
                    "charges shall be adjusted solely to the extent of statutory rate variations."
                ),
            )
        )
    else:
        findings.append(
            ContractFinding(
                code="HSN_SAC_RATE_CLARITY",
                title="HSN / SAC & GST Tax Structure Specified",
                severity="ok",
                citation_key="GST_SAC_998314",
                finding="Contract references HSN/SAC codes without risky all-inclusive ambiguity.",
                fallback_clause=(
                    "Each invoice shall explicitly display Supplier GSTIN, Recipient GSTIN, "
                    "Place of Supply under IGST Act, and valid 6-digit HSN/SAC classification."
                ),
            )
        )

    # 3. Rule 48(4) E-Invoicing / IRN Mandate
    if EINVOICE_RE.search(redacted_text):
        topics.append("E-Invoice / IRN Covered")
        findings.append(
            ContractFinding(
                code="EINVOICE_IRN_RULE_48_4",
                title="Rule 48(4) E-Invoice (IRN & QR Code) Addressed",
                severity="ok",
                citation_key="CGST_RULE_48",
                finding="E-invoicing / IRN verification requirement is present.",
                fallback_clause=(
                    "Where Rule 48(4) applies, invoices without a valid IRP-generated IRN and QR "
                    "code shall be deemed invalid tax invoices under Rule 48(5) of CGST Rules."
                ),
            )
        )
    else:
        topics.append("Missing E-Invoice / IRN Warranty")
        queries.append("Rule 48 e-invoice IRN invalid invoice")
        findings.append(
            ContractFinding(
                code="EINVOICE_IRN_RULE_48_4",
                title="Missing Rule 48(4) E-Invoice (IRN) Validity Clause",
                severity="medium",
                citation_key="CGST_RULE_48",
                finding=(
                    "No e-invoicing (IRN + QR code) declaration found. If vendor aggregate "
                    "turnover exceeds Rs. 5 Crore, any non-IRN invoice is legally void under "
                    "Rule 48(5), disallowing buyer ITC."
                ),
                fallback_clause=(
                    "E-Invoicing Declaration (Rule 48(4)): If Supplier exceeds the statutory "
                    "e-invoicing threshold, Supplier shall issue only IRN-authenticated invoices "
                    "bearing a valid QR code; otherwise Supplier shall furnish an annual signed "
                    "non-applicability declaration prior to payment release."
                ),
            )
        )

    # 4. Reverse Charge Mechanism (RCM) Triggers
    if RCM_TRIGGER_RE.search(redacted_text):
        queries.append("RCM Notification 13/2017-CTR GTA advocate residential")
        if RCM_MENTION_RE.search(redacted_text):
            topics.append("RCM Addressed")
            findings.append(
                ContractFinding(
                    code="RCM_LIABILITY_ALLOCATION",
                    title="Section 9(3) Reverse Charge (RCM) Allocated",
                    severity="ok",
                    citation_key="GST_RCM_GTA",
                    finding=(
                        "Contract triggers RCM categories and addresses reverse charge liability."
                    ),
                    fallback_clause=(
                        "Where GST applies under Reverse Charge (Notification No. 13/2017-CT(R)), "
                        "Supplier's invoice shall clearly note 'Tax payable under Reverse Charge' "
                        "and exclude forward-charge GST."
                    ),
                )
            )
        else:
            topics.append("Unallocated RCM Risk")
            findings.append(
                ContractFinding(
                    code="RCM_LIABILITY_ALLOCATION",
                    title="Potential Section 9(3) RCM Trigger Without Allocation",
                    severity="high",
                    citation_key="GST_RCM_LEGAL",
                    finding=(
                        "Detected GTA/freight, advocate/legal, residential lease, sponsorship, or "
                        "director fee wording without Reverse Charge (RCM) terms. Risks double "
                        "taxation or recipient non-compliance under Notification No. 13/2017-CT(R)."
                    ),
                    fallback_clause=(
                        "Reverse Charge Mechanism (Section 9(3)): To the extent services fall "
                        "under Notification No. 13/2017-CT(Rate) (including GTA under Sl. 1, "
                        "Advocate Legal Services under Sl. 2, or Residential Renting Sl. 5AA), "
                        "Supplier shall omit GST on invoice and Recipient shall discharge "
                        "applicable tax directly under Reverse Charge."
                    ),
                )
            )

    # 5. Mandatory Section 20 ISD Cross-Charge (w.e.f. 01.04.2025)
    if ISD_TRIGGER_RE.search(redacted_text):
        topics.append("Multi-Branch / ISD Check")
        queries.append("Section 20 mandatory ISD input service distributor 2025")
        findings.append(
            ContractFinding(
                code="ISD_SECTION_20_MANDATE",
                title="Mandatory ISD Distribution Check (Section 20 w.e.f. 01.04.2025)",
                severity="medium",
                citation_key="CGST_SEC_20",
                finding=(
                    "Multi-branch / distinct-person common service wording detected. Effective "
                    "01.04.2025, common third-party input services (including RCM) MUST be "
                    "distributed via mandatory ISD registration (FORM GSTR-6), not cross-charge."
                ),
                fallback_clause=(
                    "Distinct Person Billing (Section 20 ISD): Where services are procured on "
                    "behalf of multiple GST registrations under the same PAN, invoices shall be "
                    "addressed strictly to Recipient's designated Input Service Distributor (ISD) "
                    "GSTIN to enable mandatory distribution under Section 20."
                ),
            )
        )

    # 6. Indian Stamp Duty & Arbitration Seat
    has_arb = bool(ARBITRATION_RE.search(redacted_text))
    has_seat = bool(SEAT_INDIA_RE.search(redacted_text))
    has_stamp = bool(STAMP_DUTY_RE.search(redacted_text))
    if not has_seat or not has_stamp:
        sev = "high" if (has_arb and not has_seat) else "medium"
        topics.append("Arbitration Seat / Stamp Duty Check")
        findings.append(
            ContractFinding(
                code="STAMP_DUTY_AND_ARBITRATION_SEAT",
                title="Missing Indian Arbitration Seat or Stamp Duty Clause",
                severity=sev,
                citation_key="INDIAN_CONTRACT_STAMP",
                finding=(
                    "Agreement lacks an explicit Indian Seat of Arbitration and/or Stamp Duty "
                    "allocation clause, creating enforceability delays under the Indian Stamp Act."
                ),
                fallback_clause=(
                    "Governing Law, Arbitration Seat & Stamp Duty: This Agreement is governed by "
                    "the laws of India. Any dispute shall be referred to arbitration seated in "
                    "Mumbai/New Delhi under the Arbitration and Conciliation Act, 1996. "
                    "Applicable state stamp duty shall be borne as agreed prior to execution."
                ),
            )
        )
    else:
        findings.append(
            ContractFinding(
                code="STAMP_DUTY_AND_ARBITRATION_SEAT",
                title="Indian Governing Law, Arbitration Seat & Stamp Duty Covered",
                severity="ok",
                citation_key="INDIAN_CONTRACT_STAMP",
                finding="Agreement specifies Indian jurisdiction/seat and stamp duty compliance.",
                fallback_clause=(
                    "This Agreement shall be executed on appropriate non-judicial stamp paper or "
                    "e-stamping compliant with the applicable State Stamp Act."
                ),
            )
        )

    penalty = sum(
        25 if f.severity == "high" else 12 if f.severity == "medium" else 0 for f in findings
    )
    risk_score = min(100, penalty)
    return ContractAuditMetadata(
        contract_type=contract_type,
        risk_score=risk_score,
        detected_topics=topics,
        findings=findings,
        retrieval_queries=list(dict.fromkeys(queries))[:4],
    )


async def retrieve_contract_authorities(
    meta: ContractAuditMetadata,
    searcher: GSTHybridSearcher,
    tenant_id: str = "public",
) -> tuple[list[RetrievedClause], dict[str, float]]:
    """Retrieve supporting verified GST statutes & notifications for audited contract risks."""
    t0 = time.perf_counter()
    results = await asyncio.gather(
        *[searcher.search(query=q, top_k=3, tenant_id=tenant_id) for q in meta.retrieval_queries]
    )
    dedup: dict[str, RetrievedClause] = {}
    for res in results:
        for clause in res.clauses:
            if clause.chunk_id not in dedup:
                dedup[clause.chunk_id] = clause
    return list(dedup.values())[:8], {
        "retrieval_queries": float(len(meta.retrieval_queries)),
        "retrieval_total_ms": round((time.perf_counter() - t0) * 1000, 2),
    }
