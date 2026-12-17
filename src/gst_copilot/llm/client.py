"""Citation-locked Gemini synthesis client with Redis caching, backoff, and offline fallback."""

from __future__ import annotations

import asyncio
import hashlib
import json
import time
from dataclasses import dataclass
from typing import Any

import httpx
from redis.asyncio import Redis

from gst_copilot.config import get_settings
from gst_copilot.llm.verifier import ClaimDraft, VerifiedAnswer, verify_claims_against_clauses
from gst_copilot.retrieval.search import RetrievedClause

SYSTEM_PROMPT = """You are a strict Indian GST legal and compliance research assistant.
Rules you MUST follow:
1. Answer ONLY using the provided retrieved GST statutory clauses. Do not rely on memory.
2. Every legal statement MUST cite an exact chunk_id from the context and include a short,
   exact verbatim_quote copied directly from that chunk's text.
3. Respect effective_from / effective_to dates and linked_amendments. Mention if an amendment or
   notification modifies the rule.
4. If the provided clauses do not answer the question, set insufficient_source=true and return
   an empty claims list. Never invent section numbers, notifications, or percentages."""

RESPONSE_SCHEMA: dict[str, Any] = {
    "type": "OBJECT",
    "properties": {
        "summary": {"type": "STRING"},
        "insufficient_source": {"type": "BOOLEAN"},
        "claims": {
            "type": "ARRAY",
            "items": {
                "type": "OBJECT",
                "properties": {
                    "statement": {"type": "STRING"},
                    "chunk_id": {"type": "STRING"},
                    "citation_label": {"type": "STRING"},
                    "effective_date": {"type": "STRING"},
                    "verbatim_quote": {"type": "STRING"},
                },
                "required": [
                    "statement",
                    "chunk_id",
                    "citation_label",
                    "effective_date",
                    "verbatim_quote",
                ],
            },
        },
    },
    "required": ["summary", "insufficient_source", "claims"],
}


@dataclass(slots=True)
class SynthesisResult:
    """Verified answer payload paired with LLM timing and cache status."""

    answer: VerifiedAnswer
    model_used: str
    llm_ms: float
    verify_ms: float
    llm_cache_hit: bool


def _build_context_block(clauses: list[RetrievedClause]) -> str:
    """Format retrieved clauses with chunk IDs, dates, and linked CBIC amendments."""
    parts: list[str] = []
    for c in clauses:
        amend_txt = ""
        if c.linked_amendments:
            items = [
                f"{a['relation']} by {a['source_doc_id']} "
                f"(w.e.f. {a['effective_date']}): {a['notes']}"
                for a in c.linked_amendments[:5]
            ]
            amend_txt = "\nLinked Amendments: " + " | ".join(items)
        parts.append(
            f"--- CHUNK {c.chunk_id} ---\n"
            f"Citation: {c.section_or_rule} ({c.citation_key})\n"
            f"Heading: {c.parent_heading}\n"
            f"Page: {c.page_no} | Effective: {c.effective_from}..{c.effective_to}"
            f"{amend_txt}\n"
            f"Text:\n{c.text}\n"
        )
    return "\n".join(parts)


def _extractive_fallback(clauses: list[RetrievedClause]) -> tuple[str, list[ClaimDraft]]:
    """Deterministic fallback when no Gemini API key is configured locally."""
    if not clauses:
        return "No matching GST provisions were retrieved.", []

    top = clauses[0]
    lines = [ln.strip() for ln in top.text.splitlines() if len(ln.strip()) > 35]
    quote = lines[1] if len(lines) > 1 else (lines[0] if lines else top.text[:180])
    quote = quote[:240]
    drafts = [
        ClaimDraft(
            statement=(
                f"Top retrieved statutory clause under {top.section_or_rule} (p.{top.page_no})."
            ),
            chunk_id=top.chunk_id,
            citation_label=top.section_or_rule,
            effective_date=str(top.effective_from),
            verbatim_quote=quote,
        )
    ]
    summary = (
        f"[Offline Extractive Mode — set GEMINI_API_KEY in .env for full synthesis] "
        f"Most relevant provision: {top.section_or_rule} (Page {top.page_no})."
    )
    return summary, drafts


class GeminiSynthesisClient:
    """Calls Gemini structured JSON API with 429 exponential backoff and Redis caching."""

    def __init__(self, redis_client: Redis | None = None) -> None:
        self.settings = get_settings()
        self.redis = redis_client
        self.http = httpx.AsyncClient(timeout=45.0)

    @staticmethod
    def _answer_cache_key(query: str, clauses: list[RetrievedClause], model: str) -> str:
        ids = "|".join(c.chunk_id for c in clauses)
        raw = f"{model}|{query.strip().lower()}|{ids}"
        return f"gst:ask:v1:{hashlib.sha256(raw.encode('utf-8')).hexdigest()[:24]}"

    async def _call_gemini_json(self, query: str, context: str) -> dict[str, Any]:
        """Invoke Gemini REST generateContent with structured JSON schema and 429 retry."""
        if self.settings.llm_provider == "vertex_mumbai":
            if not self.settings.gcp_project_id:
                raise RuntimeError("GCP_PROJECT_ID required for vertex_mumbai provider")
            url = (
                f"https://{self.settings.gcp_location}-aiplatform.googleapis.com/v1/"
                f"projects/{self.settings.gcp_project_id}/locations/{self.settings.gcp_location}/"
                f"publishers/google/models/{self.settings.gemini_model}:generateContent"
            )
            headers = {"Authorization": f"Bearer {self.settings.gemini_api_key}"}
        else:
            url = (
                f"https://generativelanguage.googleapis.com/v1beta/models/"
                f"{self.settings.gemini_model}:generateContent?key={self.settings.gemini_api_key}"
            )
            headers = {}

        payload = {
            "systemInstruction": {"parts": [{"text": SYSTEM_PROMPT}]},
            "contents": [
                {
                    "role": "user",
                    "parts": [
                        {
                            "text": (
                                f"Question: {query}\n\n"
                                f"Verified GST Statutory Context:\n{context}"
                            )
                        }
                    ],
                }
            ],
            "generationConfig": {
                "temperature": 0.0,
                "responseMimeType": "application/json",
                "responseSchema": RESPONSE_SCHEMA,
            },
        }

        delay = 1.0
        for attempt in range(4):
            resp = await self.http.post(url, json=payload, headers=headers)
            if resp.status_code == 429 and attempt < 3:
                await asyncio.sleep(delay)
                delay *= 2
                continue
            resp.raise_for_status()
            data = resp.json()
            text = data["candidates"][0]["content"]["parts"][0]["text"]
            parsed: dict[str, Any] = json.loads(text)
            return parsed

        raise RuntimeError("Gemini API rate limit exceeded after retries")

    async def synthesize_and_verify(
        self, query: str, clauses: list[RetrievedClause]
    ) -> SynthesisResult:
        """Generate structured claims and run deterministic verification against clauses."""
        if not clauses:
            empty_ans = verify_claims_against_clauses(
                summary="Insufficient verified source in current GST index.",
                draft_claims=[],
                clauses=[],
                insufficient_source_flag=True,
            )
            return SynthesisResult(
                answer=empty_ans,
                model_used="none",
                llm_ms=0.0,
                verify_ms=0.0,
                llm_cache_hit=False,
            )

        has_key = bool(self.settings.gemini_api_key.strip())
        model_label = self.settings.gemini_model if has_key else "extractive_offline"
        cache_key = self._answer_cache_key(query, clauses, model_label)

        raw_llm: dict[str, Any] | None = None
        llm_cache_hit = False
        t_llm = time.perf_counter()

        if self.redis is not None and has_key:
            cached = await self.redis.get(cache_key)
            if cached:
                raw_llm = json.loads(cached)
                llm_cache_hit = True

        if raw_llm is None:
            if has_key:
                context = _build_context_block(clauses)
                raw_llm = await self._call_gemini_json(query, context)
                if self.redis is not None:
                    await self.redis.setex(
                        cache_key, self.settings.cache_ttl_seconds, json.dumps(raw_llm)
                    )
            else:
                summary_fb, drafts_fb = _extractive_fallback(clauses)
                raw_llm = {
                    "summary": summary_fb,
                    "insufficient_source": False,
                    "claims": [
                        {
                            "statement": d.statement,
                            "chunk_id": d.chunk_id,
                            "citation_label": d.citation_label,
                            "effective_date": d.effective_date,
                            "verbatim_quote": d.verbatim_quote,
                        }
                        for d in drafts_fb
                    ],
                }

        llm_ms = round((time.perf_counter() - t_llm) * 1000, 2)

        t_ver = time.perf_counter()
        drafts = [
            ClaimDraft(
                statement=str(item.get("statement", "")),
                chunk_id=str(item.get("chunk_id", "")),
                citation_label=str(item.get("citation_label", "")),
                effective_date=str(item.get("effective_date", "")),
                verbatim_quote=str(item.get("verbatim_quote", "")),
            )
            for item in raw_llm.get("claims", [])
        ]
        verified = verify_claims_against_clauses(
            summary=str(raw_llm.get("summary", "")),
            draft_claims=drafts,
            clauses=clauses,
            insufficient_source_flag=bool(raw_llm.get("insufficient_source", False)),
        )
        verify_ms = round((time.perf_counter() - t_ver) * 1000, 2)

        return SynthesisResult(
            answer=verified,
            model_used=model_label,
            llm_ms=llm_ms,
            verify_ms=verify_ms,
            llm_cache_hit=llm_cache_hit,
        )

    async def close(self) -> None:
        """Close underlying async HTTP client."""
        await self.http.aclose()
