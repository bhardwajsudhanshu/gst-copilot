"""Structure-aware PyMuPDF legal PDF chunker with exact bounding-box extraction."""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import pymupdf

# Patterns tailored to Indian Bare Acts, NACIN Topic-wise Compilations, Notifications, and Circulars
RUNNING_HEADER_RE = re.compile(
    r"^CGST\s+Act\s+and\s+Rules\s+and\s+IGST\s+Act\s+and\s+Rules$",
    re.IGNORECASE,
)
CHAPTER_RE = re.compile(
    r"^(CHAPTER\s*[-–—]?\s*[IVXLC]+(?:\s*[-–—:]\s*.*)?)$",
    re.IGNORECASE,
)
SCHEDULE_RE = re.compile(
    r"^(SCHEDULE\s+([IVXLC]+)(?:\s*\[[^\]]*\])?)$",
    re.IGNORECASE,
)
EXPLICIT_SECTION_RE = re.compile(
    r"^(?:\*\s*|\d+\s*\[\s*)?Section\s+(\d+[A-Z]{0,2})\.\s*(.*)$"
)
EXPLICIT_RULE_RE = re.compile(
    r"^(?:\*\s*|\d+\s*\[\s*)?Rules?\s+(\d+[A-Z]{0,2})\.\s*(.*)$"
)
BARE_SECTION_RE = re.compile(r"^(\d+[A-Z]{0,2})\.\s+([A-Z][^\n]{3,140})$")
PROVISO_OR_EXPLANATION_RE = re.compile(
    r"^(?:\d+\s*\[\s*)?(Provided\s+that|Provided\s+further\s+that|Explanation(?:\s*\d+)?\s*[.:—-])",
    re.IGNORECASE,
)
SUBSECTION_RE = re.compile(r"^(?:\d+\s*\[\s*)?(\(\d+[a-z]{0,2}\))\s+")

IGST_ACT_HEADER_RE = re.compile(r"^IGST\s+Act,?\s*2017$", re.IGNORECASE)
IGST_RULES_HEADER_RE = re.compile(r"^IGST\s+RULES,?(?:\s*2017)?$", re.IGNORECASE)


@dataclass(slots=True)
class BoundingBox:
    """Normalized and PDF-point bounding box for pdf.js overlay highlighting."""

    page_no: int
    x0: float
    y0: float
    x1: float
    y1: float
    page_width: float
    page_height: float

    def to_dict(self) -> dict[str, Any]:
        """Serialize bounding box with normalized [0..1] ratios for resolution-independent UI."""
        w = self.page_width or 1.0
        h = self.page_height or 1.0
        return {
            "page_no": self.page_no,
            "x0": round(self.x0, 2),
            "y0": round(self.y0, 2),
            "x1": round(self.x1, 2),
            "y1": round(self.y1, 2),
            "nx0": round(self.x0 / w, 4),
            "ny0": round(self.y0 / h, 4),
            "nx1": round(self.x1 / w, 4),
            "ny1": round(self.y1 / h, 4),
        }


@dataclass(slots=True)
class _LineSpan:
    """Internal extracted PDF line with geometry."""

    page_no: int
    page_width: float
    page_height: float
    text: str
    x0: float
    y0: float
    x1: float
    y1: float


@dataclass(slots=True)
class LegalChunk:
    """Self-contained GST legal chunk anchored to page bounding boxes."""

    chunk_id: str
    doc_id: str
    doc_type: str
    act_or_rule: str
    citation_key: str
    section_or_rule: str
    parent_heading: str
    page_no: int
    clause_text: str
    bboxes: list[BoundingBox] = field(default_factory=list)
    text_sha256: str = ""

    def __post_init__(self) -> None:
        if not self.text_sha256:
            self.text_sha256 = hashlib.sha256(self.clause_text.encode("utf-8")).hexdigest()


def _normalize_citation_key(doc_type: str, act_or_rule: str, identifier: str) -> str:
    """Create canonical citation keys such as CGST_SEC_16 or CGST_RULE_86B."""
    prefix = "GST"
    upper_act = act_or_rule.upper()
    if "CGST" in upper_act:
        prefix = "CGST"
    elif "IGST" in upper_act:
        prefix = "IGST"
    elif "UTGST" in upper_act:
        prefix = "UTGST"

    clean_id = re.sub(r"[^A-Z0-9]+", "_", identifier.upper()).strip("_")
    if clean_id.startswith("SCHEDULE_"):
        return f"{prefix}_{clean_id}"
    if "rule" in doc_type.lower():
        return f"{prefix}_RULE_{clean_id}"
    if "notif" in doc_type.lower():
        return f"{prefix}_NOTIF_{clean_id}"
    if "circ" in doc_type.lower():
        return f"{prefix}_CIRC_{clean_id}"
    return f"{prefix}_SEC_{clean_id}"


def _merge_line_bboxes(lines: list[_LineSpan]) -> list[BoundingBox]:
    """Merge consecutive line boxes per page into clean block rectangles."""
    if not lines:
        return []
    by_page: dict[int, list[_LineSpan]] = {}
    for ln in lines:
        by_page.setdefault(ln.page_no, []).append(ln)

    merged: list[BoundingBox] = []
    for page_no, page_lines in sorted(by_page.items()):
        merged.append(
            BoundingBox(
                page_no=page_no,
                x0=min(ln.x0 for ln in page_lines),
                y0=min(ln.y0 for ln in page_lines),
                x1=max(ln.x1 for ln in page_lines),
                y1=max(ln.y1 for ln in page_lines),
                page_width=page_lines[0].page_width,
                page_height=page_lines[0].page_height,
            )
        )
    return merged


class LegalPDFChunker:
    """Parses GST PDFs by Section/Rule/Schedule/Proviso while preserving page bounding boxes."""

    def __init__(self, max_chunk_chars: int = 1800, min_chunk_chars: int = 120) -> None:
        self.max_chunk_chars = max_chunk_chars
        self.min_chunk_chars = min_chunk_chars

    def extract_lines(self, pdf_path: Path) -> list[_LineSpan]:
        """Extract clean lines and bounding boxes from all pages using PyMuPDF."""
        lines: list[_LineSpan] = []
        with pymupdf.open(pdf_path) as doc:
            for page_idx, page in enumerate(doc, start=1):
                rect = page.rect
                page_dict = page.get_text("dict", sort=True)
                for block in page_dict.get("blocks", []):
                    if block.get("type") != 0:
                        continue
                    for line in block.get("lines", []):
                        spans = line.get("spans", [])
                        text = "".join(span.get("text", "") for span in spans).strip()
                        text = re.sub(r"\s+", " ", text)
                        if not text:
                            continue
                        if RUNNING_HEADER_RE.match(text):
                            continue
                        if re.fullmatch(r"(?:Page\s*)?\d{1,4}(?:\s+of\s+\d{1,4})?", text, re.I):
                            continue
                        bbox = line.get("bbox", (0.0, 0.0, 0.0, 0.0))
                        lines.append(
                            _LineSpan(
                                page_no=page_idx,
                                page_width=float(rect.width),
                                page_height=float(rect.height),
                                text=text,
                                x0=float(bbox[0]),
                                y0=float(bbox[1]),
                                x1=float(bbox[2]),
                                y1=float(bbox[3]),
                            )
                        )
        return lines

    def chunk_pdf(
        self,
        pdf_path: Path,
        doc_id: str,
        doc_type: str,
        act_or_rule: str,
        version_num: int = 1,
    ) -> list[LegalChunk]:
        """Split single or multi-act GST PDFs into structure-aware clauses with bounding boxes."""
        lines = self.extract_lines(pdf_path)
        if not lines:
            return []

        has_explicit_headers = any(
            EXPLICIT_SECTION_RE.match(ln.text) or EXPLICIT_RULE_RE.match(ln.text) for ln in lines
        )

        # Skip TOC / cover frontmatter in compilations that begin with an INDEX section
        start_idx = 0
        has_index = any(ln.text.strip().upper() == "INDEX" for ln in lines[:120])
        if has_index:
            for idx, ln in enumerate(lines):
                if EXPLICIT_SECTION_RE.match(ln.text) or EXPLICIT_RULE_RE.match(ln.text):
                    # Back up to include preceding CHAPTER header if immediately above
                    start_idx = max(0, idx - 3)
                    break

        active_doc_type = doc_type
        active_act_or_rule = act_or_rule
        in_igst_part = "IGST" in act_or_rule.upper()
        in_schedule = False

        current_chapter = ""
        current_label = "Preamble / General"
        current_citation_key = _normalize_citation_key(
            active_doc_type, active_act_or_rule, "PREAMBLE"
        )
        buffer_lines: list[_LineSpan] = []
        chunks: list[LegalChunk] = []
        chunk_counter = 0

        def flush_buffer() -> None:
            nonlocal chunk_counter, buffer_lines
            if not buffer_lines:
                return
            full_text = "\n".join(ln.text for ln in buffer_lines).strip()
            if len(full_text) < 20:
                buffer_lines = []
                return

            sub_groups = self._split_oversized_lines(buffer_lines)
            for part_idx, group in enumerate(sub_groups, start=1):
                chunk_counter += 1
                group_text = "\n".join(ln.text for ln in group).strip()
                suffix = f"_p{part_idx}" if len(sub_groups) > 1 else ""
                chunk_id = (
                    f"{doc_id}_v{version_num}_{current_citation_key}_{chunk_counter:04d}{suffix}"
                )
                chunks.append(
                    LegalChunk(
                        chunk_id=chunk_id,
                        doc_id=doc_id,
                        doc_type=active_doc_type,
                        act_or_rule=active_act_or_rule,
                        citation_key=current_citation_key,
                        section_or_rule=current_label,
                        parent_heading=current_chapter,
                        page_no=group[0].page_no,
                        clause_text=group_text,
                        bboxes=_merge_line_bboxes(group),
                    )
                )
            buffer_lines = []

        for ln in lines[start_idx:]:
            txt = ln.text.strip()

            # Detect transitions inside combined CGST + IGST compilations
            if IGST_ACT_HEADER_RE.match(txt):
                flush_buffer()
                in_igst_part = True
                in_schedule = False
                active_doc_type = "igst_act"
                active_act_or_rule = "IGST Act 2017"
                continue

            if IGST_RULES_HEADER_RE.match(txt):
                flush_buffer()
                in_igst_part = True
                in_schedule = False
                active_doc_type = "igst_rule"
                active_act_or_rule = "IGST Rules 2017"
                continue

            if txt == "ACT" and not in_igst_part:
                flush_buffer()
                in_schedule = False
                active_doc_type = "cgst_act"
                active_act_or_rule = "CGST Act 2017"
                continue

            if txt == "RULES" and not in_igst_part:
                flush_buffer()
                in_schedule = False
                active_doc_type = "cgst_rule"
                active_act_or_rule = "CGST Rules 2017"
                continue

            chap_match = CHAPTER_RE.match(txt)
            if chap_match:
                flush_buffer()
                in_schedule = False
                current_chapter = chap_match.group(1)
                continue

            sched_match = SCHEDULE_RE.match(txt)
            if sched_match:
                flush_buffer()
                in_schedule = True
                roman = sched_match.group(2).upper()
                current_label = sched_match.group(1)
                current_citation_key = _normalize_citation_key(
                    active_doc_type, active_act_or_rule, f"SCHEDULE_{roman}"
                )
                buffer_lines.append(ln)
                continue

            sec_match = EXPLICIT_SECTION_RE.match(txt)
            if sec_match:
                ident = sec_match.group(1).upper()
                title = sec_match.group(2).strip().rstrip(".-")
                if not title or re.search(r"[A-Za-z]{2,}", title):
                    flush_buffer()
                    in_schedule = False
                    if not in_igst_part and active_doc_type == "cgst_rule":
                        active_doc_type = "cgst_act"
                        active_act_or_rule = "CGST Act 2017"
                    current_label = f"Section {ident}: {title}" if title else f"Section {ident}"
                    current_citation_key = _normalize_citation_key(
                        active_doc_type, active_act_or_rule, ident
                    )
                    buffer_lines.append(ln)
                    continue

            rule_match = EXPLICIT_RULE_RE.match(txt)
            if rule_match:
                ident = rule_match.group(1).upper()
                title = rule_match.group(2).strip().rstrip(".-")
                if not title or re.search(r"[A-Za-z]{2,}", title):
                    flush_buffer()
                    in_schedule = False
                    if in_igst_part:
                        active_doc_type = "igst_rule"
                        active_act_or_rule = "IGST Rules 2017"
                    else:
                        active_doc_type = "cgst_rule"
                        active_act_or_rule = "CGST Rules 2017"
                    current_label = f"Rule {ident}: {title}" if title else f"Rule {ident}"
                    current_citation_key = _normalize_citation_key(
                        active_doc_type, active_act_or_rule, ident
                    )
                    buffer_lines.append(ln)
                    continue

            # Fallback for single bare-act PDFs that use "16. Title" without "Section " prefix
            if not has_explicit_headers and not in_schedule:
                bare_match = BARE_SECTION_RE.match(txt)
                if bare_match:
                    flush_buffer()
                    ident = bare_match.group(1).upper()
                    title = bare_match.group(2).strip().rstrip(".-")
                    kind = "Rule" if "rule" in active_doc_type.lower() else "Section"
                    current_label = f"{kind} {ident}: {title}"
                    current_citation_key = _normalize_citation_key(
                        active_doc_type, active_act_or_rule, ident
                    )
                    buffer_lines.append(ln)
                    continue

            buffer_lines.append(ln)

        flush_buffer()
        return chunks

    def _split_oversized_lines(self, lines: list[_LineSpan]) -> list[list[_LineSpan]]:
        """Split oversized sections cleanly on Proviso, Explanation, or Sub-section boundaries."""
        total_len = sum(len(ln.text) + 1 for ln in lines)
        if total_len <= self.max_chunk_chars:
            return [lines]

        groups: list[list[_LineSpan]] = []
        current: list[_LineSpan] = []
        current_len = 0

        for ln in lines:
            is_boundary = bool(
                PROVISO_OR_EXPLANATION_RE.match(ln.text) or SUBSECTION_RE.match(ln.text)
            )
            too_long = current_len + len(ln.text) > self.max_chunk_chars
            soft_boundary = is_boundary and current_len > self.max_chunk_chars * 0.6
            if current and current_len >= self.min_chunk_chars and (too_long or soft_boundary):
                groups.append(current)
                current = []
                current_len = 0

            current.append(ln)
            current_len += len(ln.text) + 1

        if current:
            groups.append(current)
        return groups
