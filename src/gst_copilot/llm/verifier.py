"""Deterministic post-generation citation and verbatim-quote verifier."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from difflib import SequenceMatcher
from typing import Any

from gst_copilot.retrieval.search import RetrievedClause

_WS_RE = re.compile(r"\s+")
_HYPHEN_BREAK_RE = re.compile(r"-\s+")


def normalize_legal_text(text: str) -> str:
    """Normalize PDF line wraps, hyphenation breaks, and whitespace for quote matching."""
    cleaned = _HYPHEN_BREAK_RE.sub("-", text)
    cleaned = _WS_RE.sub(" ", cleaned).strip().lower()
    # Normalize curly quotes and dashes often emitted differently by LLMs vs PDFs
    cleaned = (
        cleaned.replace("“", '"')
        .replace("”", '"')
        .replace("’", "'")
        .replace("‘", "'")
        .replace("–", "-")
        .replace("—", "-")
    )
    return cleaned


@dataclass(slots=True)
class ClaimDraft:
    """Raw structured claim returned by the LLM before deterministic verification."""

    statement: str
    chunk_id: str
    citation_label: str
    effective_date: str
    verbatim_quote: str


@dataclass(slots=True)
class VerifiedClaim:
    """Claim enriched with deterministic verification score and PDF bounding-box anchors."""

    statement: str
    chunk_id: str
    citation_label: str
    effective_date: str
    verbatim_quote: str
    verified: bool
    match_score: float
    doc_id: str = ""
    page_no: int = 0
    bboxes: list[dict[str, Any]] = field(default_factory=list)


@dataclass(slots=True)
class VerifiedAnswer:
    """Final verified compliance response guaranteed to trace back to retrieved clauses."""

    summary: str
    claims: list[VerifiedClaim]
    insufficient_source: bool
    grounded_ratio: float
    rejected_count: int


def _quote_match_score(quote: str, source_text: str) -> float:
    """Compute [0..1] match score between an LLM quote and retrieved PDF clause text."""
    norm_quote = normalize_legal_text(quote)
    norm_src = normalize_legal_text(source_text)
    if not norm_quote or len(norm_quote) < 8:
        return 0.0
    if norm_quote in norm_src:
        return 1.0

    # Handle minor ellipsis or single-word punctuation diffs using token overlap + sliding window
    quote_words = [w for w in re.findall(r"[a-z0-9]+", norm_quote) if len(w) > 1]
    if not quote_words:
        return 0.0
    src_words = set(re.findall(r"[a-z0-9]+", norm_src))
    token_recall = sum(1 for w in quote_words if w in src_words) / len(quote_words)

    if token_recall < 0.75:
        return round(token_recall * 0.7, 3)

    # Best fuzzy match over matching-length windows
    q_len = len(norm_quote)
    if len(norm_src) <= q_len:
        ratio = SequenceMatcher(None, norm_quote, norm_src).ratio()
        return round(max(ratio, token_recall * 0.85), 3)

    step = max(q_len // 4, 20)
    best_ratio = 0.0
    for idx in range(0, len(norm_src) - q_len + 1, step):
        window = norm_src[idx : idx + q_len + 20]
        ratio = SequenceMatcher(None, norm_quote, window).ratio()
        if ratio > best_ratio:
            best_ratio = ratio
            if best_ratio >= 0.92:
                break
    return round(max(best_ratio, token_recall * 0.85), 3)


def verify_claims_against_clauses(
    summary: str,
    draft_claims: list[ClaimDraft],
    clauses: list[RetrievedClause],
    insufficient_source_flag: bool = False,
    min_quote_score: float = 0.72,
) -> VerifiedAnswer:
    """Verify every LLM claim against retrieved chunks; drop or flag hallucinated citations."""
    clauses_by_id = {c.chunk_id: c for c in clauses}
    verified_claims: list[VerifiedClaim] = []
    rejected = 0

    for draft in draft_claims:
        clause = clauses_by_id.get(draft.chunk_id)
        if clause is None:
            rejected += 1
            continue

        score = _quote_match_score(draft.verbatim_quote, clause.text)
        is_verified = score >= min_quote_score
        if not is_verified:
            rejected += 1
            continue

        verified_claims.append(
            VerifiedClaim(
                statement=draft.statement,
                chunk_id=draft.chunk_id,
                citation_label=draft.citation_label or clause.section_or_rule,
                effective_date=draft.effective_date or str(clause.effective_from),
                verbatim_quote=draft.verbatim_quote,
                verified=True,
                match_score=score,
                doc_id=clause.doc_id,
                page_no=clause.page_no,
                bboxes=clause.bboxes,
            )
        )

    total_attempted = len(verified_claims) + rejected
    grounded_ratio = round(len(verified_claims) / total_attempted, 3) if total_attempted else 0.0
    insufficient = insufficient_source_flag or (len(verified_claims) == 0)

    final_summary = summary
    if insufficient and len(verified_claims) == 0:
        final_summary = (
            "Insufficient verified source in retrieved GST provisions to make a grounded claim. "
            "Review the retrieved statutory clauses directly."
        )

    return VerifiedAnswer(
        summary=final_summary,
        claims=verified_claims,
        insufficient_source=insufficient,
        grounded_ratio=grounded_ratio,
        rejected_count=rejected,
    )
