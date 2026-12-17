"""Local DPDP PII redactor masking GSTIN, PAN, DIN, phone, email, and taxpayer names."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

# Official Indian GSTIN (15 chars) and PAN (10 chars) formats
GSTIN_RE = re.compile(r"\b\d{2}[A-Z]{5}\d{4}[A-Z][1-9A-Z]Z[0-9A-Z]\b")
PAN_RE = re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b")
EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
PHONE_RE = re.compile(r"(?<!\d)(?:\+91[\s-]?)?[6-9]\d{9}(?!\d)")
DIN_RE = re.compile(r"\b(?:DIN|RFN)\s*[:#-]?\s*([0-9A-Z]{15,24})\b", re.IGNORECASE)
TAXPAYER_NAME_RE = re.compile(
    r"(?:(?:Name\s+of\s+(?:the\s+)?(?:Taxpayer|Registered\s+Person|Noticee)|To)\s*[:\-]\s*|M/s\.?\s+)"
    r"([A-Z][A-Za-z0-9&.,'() -]{2,80}?)(?=\s*(?:\n|,|\bGSTIN\b|\bAddress\b|$))",
    re.MULTILINE,
)


@dataclass(slots=True)
class RedactionResult:
    """Output of deterministic local PII redaction prior to external LLM calls."""

    redacted_text: str
    counts: dict[str, int] = field(default_factory=dict)
    placeholders: dict[str, str] = field(default_factory=dict)

    @property
    def total_redacted(self) -> int:
        return sum(self.counts.values())


def redact_pii(text: str) -> RedactionResult:
    """Mask taxpayer identifiers locally so raw PII never leaves to external LLM endpoints."""
    counts: dict[str, int] = {}
    placeholders: dict[str, str] = {}
    seen_values: dict[str, str] = {}

    def _replace(category: str, value: str) -> str:
        if value in seen_values:
            return seen_values[value]
        idx = counts.get(category, 0) + 1
        counts[category] = idx
        token = f"[{category}_{idx}]"
        seen_values[value] = token
        placeholders[token] = value
        return token

    out = GSTIN_RE.sub(lambda m: _replace("GSTIN", m.group(0)), text)
    out = PAN_RE.sub(lambda m: _replace("PAN", m.group(0)), out)
    out = EMAIL_RE.sub(lambda m: _replace("EMAIL", m.group(0)), out)
    out = PHONE_RE.sub(lambda m: _replace("PHONE", m.group(0)), out)
    out = DIN_RE.sub(
        lambda m: m.group(0).replace(m.group(1), _replace("DIN", m.group(1))),
        out,
    )
    out = TAXPAYER_NAME_RE.sub(
        lambda m: m.group(0).replace(m.group(1), _replace("TAXPAYER", m.group(1).strip())),
        out,
    )
    return RedactionResult(redacted_text=out, counts=counts, placeholders=placeholders)
