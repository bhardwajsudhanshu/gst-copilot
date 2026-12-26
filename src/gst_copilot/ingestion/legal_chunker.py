"""Structure-aware PyMuPDF legal PDF chunker with exact bounding-box extraction."""

from __future__ import annotations

import hashlib
import logging
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import pymupdf

logger = logging.getLogger(__name__)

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
SUBSECTION_RE = re.compile(
    r"^(?:\d{1,3}\s*\[\s*)?(?:\(\s*(?:\d+[a-z]{0,2}|[a-z]{1,4})\s*\))\s*",
    re.IGNORECASE,
)
NUMBERED_SUBSECTION_RE = re.compile(r"^(?:\d{1,3}\s*\[\s*)?\(\s*\d{1,3}\s*\)")
LETTERED_ITEM_RE = re.compile(
    r"^(?:\d{1,3}\s*\[\s*)?\(\s*(?:\d{1,3}[a-z]{1,2}|[a-z]{1,4})\s*\)",
    re.IGNORECASE,
)
FOOTNOTE_LINE_RE = re.compile(
    r"^\s*(?:\[\s*)?\d{1,2}\s*(?:\]|[\.\)])?\s*[*\u2020]?\s*"
    r"(?:Inserted|Substituted|Omitted|Deleted)\b",
    re.IGNORECASE,
)
LEADING_FOOTNOTE_MARKER_RE = re.compile(r"^\s*\d{1,2}\s*\[\s*(?=[A-Z(\[])")
HISTORICAL_VERSION_START_RE = re.compile(
    r"^(?:(?:\*{1,2}\s*)?(?:Rules?|Sections?)\s+\d+[A-Z]{0,2}\b.*"
    r"\b(?:earlier|previously)\s+substituted\b|"
    r".*\bBefore\s+substitution,\s*the\s+version\s+was)",
    re.IGNORECASE,
)


def _is_footnote_line(text: str) -> bool:
    """Return True for bare-act/CBIC amendment footnote lines separated from operative text."""
    return bool(FOOTNOTE_LINE_RE.match(text.strip()))


def _looks_like_list_lead_in(text: str) -> bool:
    """Return True when a line introduces a following list (ends with dash/colon or 'namely')."""
    stripped = text.strip()
    lowered = stripped.lower()
    return (
        stripped.endswith(("-", ":", ":-", "\u2013", "\u2014"))
        or "namely" in lowered
        or "following" in lowered
    )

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
    font_size: float = 0.0
    is_italic: bool = False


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
    footnotes: str = ""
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

    def __init__(
        self,
        max_chunk_chars: int = 1800,
        min_chunk_chars: int = 120,
        enable_ocr: bool = True,
        ocr_language: str = "eng",
        ocr_dpi: int = 200,
    ) -> None:
        self.max_chunk_chars = max_chunk_chars
        self.min_chunk_chars = min_chunk_chars
        self.enable_ocr = enable_ocr
        self.ocr_language = ocr_language
        self.ocr_dpi = ocr_dpi
        self._ocr_warned = False

    @staticmethod
    def _lines_from_page_dict(
        page_dict: dict[str, Any], page_no: int, width: float, height: float
    ) -> list[_LineSpan]:
        """Convert a PyMuPDF page dict into cleaned _LineSpan records with geometry."""
        page_lines: list[_LineSpan] = []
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
                text = LEADING_FOOTNOTE_MARKER_RE.sub("", text).strip()
                if not text:
                    continue
                bbox = line.get("bbox", (0.0, 0.0, 0.0, 0.0))
                nonempty_spans = [sp for sp in spans if sp.get("text", "").strip()]
                size_values = [float(sp.get("size", 0.0)) for sp in nonempty_spans]
                is_italic = bool(nonempty_spans) and all(
                    "italic" in str(sp.get("font", "")).lower()
                    or "oblique" in str(sp.get("font", "")).lower()
                    for sp in nonempty_spans
                )
                page_lines.append(
                    _LineSpan(
                        page_no=page_no,
                        page_width=float(width),
                        page_height=float(height),
                        text=text,
                        x0=float(bbox[0]),
                        y0=float(bbox[1]),
                        x1=float(bbox[2]),
                        y1=float(bbox[3]),
                        font_size=max(size_values) if size_values else 0.0,
                        is_italic=is_italic,
                    )
                )
        return page_lines

    def _extract_page_ocr(
        self, page: pymupdf.Page, page_no: int, width: float, height: float
    ) -> list[_LineSpan]:
        """Run optional Tesseract OCR for a page with no selectable text layer."""
        if not self.enable_ocr:
            return []
        try:
            textpage = page.get_textpage_ocr(
                language=self.ocr_language,
                dpi=self.ocr_dpi,
                full=True,
            )
            page_dict = page.get_text("dict", textpage=textpage, sort=True)
            return self._lines_from_page_dict(page_dict, page_no, width, height)
        except Exception as exc:
            if not self._ocr_warned:
                logger.warning(
                    "OCR fallback unavailable for scanned page %s (install Tesseract + "
                    "tessdata to enable OCR): %s",
                    page_no,
                    exc,
                )
                self._ocr_warned = True
            return []

    def extract_lines(self, pdf_path: Path) -> list[_LineSpan]:
        """Extract clean lines and bounding boxes from all pages using PyMuPDF."""
        lines: list[_LineSpan] = []
        with pymupdf.open(pdf_path) as doc:
            for page_idx, page in enumerate(doc, start=1):
                rect = page.rect
                page_dict = page.get_text("dict", sort=True)
                page_lines = self._lines_from_page_dict(
                    page_dict, page_idx, float(rect.width), float(rect.height)
                )
                if not page_lines:
                    page_lines = self._extract_page_ocr(
                        page, page_idx, float(rect.width), float(rect.height)
                    )
                lines.extend(page_lines)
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
            footnote_lines: list[str] = []
            body_lines: list[_LineSpan] = []
            in_footnote = False
            footnote_page: int | None = None
            in_historical_version = False
            for ln in buffer_lines:
                if not in_historical_version and HISTORICAL_VERSION_START_RE.match(ln.text.strip()):
                    in_historical_version = True
                if in_historical_version:
                    footnote_lines.append(ln.text)
                elif _is_footnote_line(ln.text):
                    in_footnote = True
                    footnote_page = ln.page_no
                    footnote_lines.append(ln.text)
                elif in_footnote and (ln.page_no == footnote_page or ln.is_italic):
                    footnote_lines.append(ln.text)
                else:
                    in_footnote = False
                    footnote_page = None
                    body_lines.append(ln)
            full_text = "\n".join(ln.text for ln in body_lines).strip()
            if len(full_text) < 20:
                buffer_lines = []
                return

            sub_groups = self._split_oversized_lines(body_lines)
            for part_idx, group in enumerate(sub_groups, start=1):
                chunk_counter += 1
                group_text = "\n".join(ln.text for ln in group).strip()
                suffix = f"_p{part_idx}" if len(sub_groups) > 1 else ""
                chunk_id = (
                    f"{doc_id}_v{version_num}_{current_citation_key}_{chunk_counter:04d}{suffix}"
                )
                chunk_footnotes = (
                    "\n".join(footnote_lines) if part_idx == len(sub_groups) else ""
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
                        footnotes=chunk_footnotes,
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

    def _split_by_lines(self, lines: list[_LineSpan]) -> list[list[_LineSpan]]:
        """Last-resort line-cap split for a single boundary unit larger than the cap."""
        groups: list[list[_LineSpan]] = []
        current: list[_LineSpan] = []
        current_len = 0
        for ln in lines:
            ln_len = len(ln.text) + 1
            if current and current_len + ln_len > self.max_chunk_chars:
                groups.append(current)
                current = []
                current_len = 0
            current.append(ln)
            current_len += ln_len
        if current:
            groups.append(current)
        return groups

    def _pack_units(self, units: list[list[_LineSpan]]) -> list[list[_LineSpan]]:
        """Greedily pack boundary-aligned units up to the cap without breaking a unit."""
        groups: list[list[_LineSpan]] = []
        current: list[_LineSpan] = []
        current_len = 0
        for unit in units:
            unit_len = sum(len(ln.text) + 1 for ln in unit)
            if unit_len > self.max_chunk_chars:
                if current:
                    groups.append(current)
                    current = []
                    current_len = 0
                groups.extend(self._split_oversized_unit(unit))
                continue
            if current and current_len + unit_len > self.max_chunk_chars:
                groups.append(current)
                current = []
                current_len = 0
            current.extend(unit)
            current_len += unit_len
        if current:
            groups.append(current)
        return groups

    def _split_oversized_unit(self, unit: list[_LineSpan]) -> list[list[_LineSpan]]:
        """Split an oversized unit at inner boundaries (e.g. lists), line-cap as last resort."""
        sub_units: list[list[_LineSpan]] = []
        current: list[_LineSpan] = []
        for ln in unit:
            is_boundary = bool(
                PROVISO_OR_EXPLANATION_RE.match(ln.text)
                or NUMBERED_SUBSECTION_RE.match(ln.text)
                or LETTERED_ITEM_RE.match(ln.text)
            )
            if current and is_boundary:
                sub_units.append(current)
                current = []
            current.append(ln)
        if current:
            sub_units.append(current)

        groups: list[list[_LineSpan]] = []
        current_group: list[_LineSpan] = []
        current_len = 0
        for sub in sub_units:
            sub_len = sum(len(ln.text) + 1 for ln in sub)
            if sub_len > self.max_chunk_chars:
                if current_group:
                    groups.append(current_group)
                    current_group = []
                    current_len = 0
                groups.extend(self._split_by_lines(sub))
                continue
            if current_group and current_len + sub_len > self.max_chunk_chars:
                groups.append(current_group)
                current_group = []
                current_len = 0
            current_group.extend(sub)
            current_len += sub_len
        if current_group:
            groups.append(current_group)
        return groups

    def _split_oversized_lines(self, lines: list[_LineSpan]) -> list[list[_LineSpan]]:
        """Split oversized clauses at legal boundaries, never in the middle of a list item.

        Natural units start at sub-sections (``(1)``, ``(aa)``, ``(i)``), provisos, and
        Explanations. Consecutive lettered/roman list items stay together in one block; blocks are
        greedily packed up to ``max_chunk_chars`` so every new chunk starts at a legal boundary.
        Only a single boundary unit larger than the cap is split (at inner list boundaries first,
        then by lines as a last resort).
        """
        total_len = sum(len(ln.text) + 1 for ln in lines)
        if total_len <= self.max_chunk_chars:
            return [lines]

        blocks: list[list[_LineSpan]] = []
        block_is_list: list[bool] = []
        for ln in lines:
            is_lettered = bool(LETTERED_ITEM_RE.match(ln.text))
            is_boundary = bool(
                PROVISO_OR_EXPLANATION_RE.match(ln.text)
                or NUMBERED_SUBSECTION_RE.match(ln.text)
                or is_lettered
            )
            if not is_boundary:
                if blocks:
                    blocks[-1].append(ln)
                else:
                    blocks.append([ln])
                    block_is_list.append(False)
            elif is_lettered and blocks and block_is_list[-1]:
                blocks[-1].append(ln)
            elif is_lettered and blocks:
                lead_in: list[_LineSpan] = []
                if blocks[-1] and _looks_like_list_lead_in(blocks[-1][-1].text):
                    prev_len = sum(len(item.text) + 1 for item in blocks[-1])
                    if prev_len <= 700:
                        lead_in = blocks.pop()
                        block_is_list.pop()
                    else:
                        lead_in = [blocks[-1].pop()]
                        if not blocks[-1]:
                            blocks.pop()
                            block_is_list.pop()
                blocks.append([*lead_in, ln])
                block_is_list.append(True)
            else:
                blocks.append([ln])
                block_is_list.append(is_lettered)
        return self._pack_units(blocks)
