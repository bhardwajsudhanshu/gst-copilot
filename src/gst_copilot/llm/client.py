"""Citation-locked Vertex AI Gemini client authenticated via GCP project service account JSON."""

from __future__ import annotations

import asyncio
import hashlib
import json
import time
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import httpx
from google.auth.transport.requests import Request as GoogleAuthRequest
from google.oauth2 import service_account
from redis.asyncio import Redis

from gst_copilot.config import get_settings
from gst_copilot.llm.verifier import ClaimDraft, VerifiedAnswer, verify_claims_against_clauses
from gst_copilot.retrieval.search import RetrievedClause

VERTEX_SCOPES = ("https://www.googleapis.com/auth/cloud-platform",)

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
    """Deterministic fallback when no GCP service account JSON is configured locally."""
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
        f"[Offline Extractive Mode — drop your GCP project JSON into credentials/ "
        f"for live Vertex AI Gemini] Most relevant provision: {top.section_or_rule} "
        f"(Page {top.page_no})."
    )
    return summary, drafts


class GeminiSynthesisClient:
    """Vertex AI Gemini client using GCP service account JSON, Redis cache, and 429 backoff."""

    def __init__(self, redis_client: Redis | None = None) -> None:
        self.settings = get_settings()
        self.redis = redis_client
        self.http = httpx.AsyncClient(timeout=45.0)
        self._creds: service_account.Credentials | None = None
        self._creds_path: Path | None = None
        self._project_id: str = ""
        self._mem_daily_calls: dict[str, int] = {}

    async def get_daily_usage(self) -> dict[str, int]:
        """Return today's uncached Vertex AI call count and configured daily cap."""
        day_key = datetime.now(UTC).strftime("%Y-%m-%d")
        redis_key = f"gst:llm_calls:{day_key}"
        used = self._mem_daily_calls.get(day_key, 0)
        if self.redis is not None:
            raw = await self.redis.get(redis_key)
            if raw is not None:
                used = int(raw)
        return {
            "llm_calls_today": used,
            "max_llm_calls_per_day": self.settings.max_llm_calls_per_day,
        }

    async def _try_consume_daily_budget(self) -> bool:
        """Increment daily Vertex call counter; return False when MAX_LLM_CALLS_PER_DAY is hit."""
        cap = self.settings.max_llm_calls_per_day
        if cap <= 0:
            return False
        day_key = datetime.now(UTC).strftime("%Y-%m-%d")
        redis_key = f"gst:llm_calls:{day_key}"

        if self.redis is not None:
            count = int(await self.redis.incr(redis_key))
            if count == 1:
                await self.redis.expire(redis_key, 172800)
            if count > cap:
                await self.redis.decr(redis_key)
                return False
            return True

        current = self._mem_daily_calls.get(day_key, 0)
        if current >= cap:
            return False
        self._mem_daily_calls[day_key] = current + 1
        return True

    def _resolve_auth_config(self) -> tuple[Path | None, str]:
        """Find service account JSON and extract GCP project_id cleanly."""
        creds_path = self.settings.resolve_credentials_path()
        if creds_path is None:
            return None, ""

        project_id = self.settings.gcp_project_id.strip()
        if not project_id:
            raw_json = json.loads(creds_path.read_text(encoding="utf-8"))
            project_id = str(raw_json.get("project_id", "")).strip()
        return creds_path, project_id

    async def _get_bearer_token(self, creds_path: Path) -> str:
        """Load and refresh OAuth2 access token only when missing or expired."""
        if self._creds is None or self._creds_path != creds_path:
            self._creds = service_account.Credentials.from_service_account_file(
                str(creds_path), scopes=list(VERTEX_SCOPES)
            )
            self._creds_path = creds_path

        if not self._creds.valid or not self._creds.token:
            await asyncio.to_thread(self._creds.refresh, GoogleAuthRequest())

        if not self._creds.token:
            raise RuntimeError("Failed to obtain OAuth2 access token from GCP JSON")
        return str(self._creds.token)

    def _vertex_endpoint(self, project_id: str) -> str:
        """Build Vertex AI regional Gemini endpoint (defaults to asia-south1 Mumbai)."""
        location = self.settings.gcp_location
        model = self.settings.gemini_model
        return (
            f"https://{location}-aiplatform.googleapis.com/v1/"
            f"projects/{project_id}/locations/{location}/"
            f"publishers/google/models/{model}:generateContent"
        )

    @staticmethod
    def _answer_cache_key(query: str, clauses: list[RetrievedClause], model: str) -> str:
        ids = "|".join(c.chunk_id for c in clauses)
        raw = f"{model}|{query.strip().lower()}|{ids}"
        return f"gst:ask:v1:{hashlib.sha256(raw.encode('utf-8')).hexdigest()[:24]}"

    async def _call_vertex_gemini(
        self, query: str, context: str, creds_path: Path, project_id: str
    ) -> dict[str, Any]:
        """Invoke Vertex AI Gemini with OAuth2 Bearer token, JSON schema, and 429 retry."""
        url = self._vertex_endpoint(project_id)
        token = await self._get_bearer_token(creds_path)
        headers = {"Authorization": f"Bearer {token}"}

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
            if resp.status_code == 401 and attempt == 0:
                self._creds = None
                token = await self._get_bearer_token(creds_path)
                headers["Authorization"] = f"Bearer {token}"
                continue
            if resp.status_code == 429 and attempt < 3:
                await asyncio.sleep(delay)
                delay *= 2
                continue
            resp.raise_for_status()
            data = resp.json()
            text = data["candidates"][0]["content"]["parts"][0]["text"]
            parsed: dict[str, Any] = json.loads(text)
            return parsed

        raise RuntimeError("Vertex AI Gemini rate limit exceeded after retries")

    async def synthesize_and_verify(
        self, query: str, clauses: list[RetrievedClause]
    ) -> SynthesisResult:
        """Generate structured claims via Vertex AI Gemini and verify against clauses."""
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

        creds_path, project_id = self._resolve_auth_config()
        has_vertex = creds_path is not None and bool(project_id)
        model_label = (
            f"vertex:{self.settings.gcp_location}/{self.settings.gemini_model}"
            if has_vertex
            else "extractive_offline"
        )
        cache_key = self._answer_cache_key(query, clauses, model_label)

        raw_llm: dict[str, Any] | None = None
        llm_cache_hit = False
        t_llm = time.perf_counter()

        if self.redis is not None and has_vertex:
            cached = await self.redis.get(cache_key)
            if cached:
                raw_llm = json.loads(cached)
                llm_cache_hit = True

        if raw_llm is None:
            if has_vertex and creds_path is not None:
                within_budget = await self._try_consume_daily_budget()
                if within_budget:
                    context = _build_context_block(clauses)
                    raw_llm = await self._call_vertex_gemini(
                        query, context, creds_path, project_id
                    )
                    if self.redis is not None:
                        await self.redis.setex(
                            cache_key, self.settings.cache_ttl_seconds, json.dumps(raw_llm)
                        )
                else:
                    model_label = "extractive_budget_guard"
                    summary_fb, drafts_fb = _extractive_fallback(clauses)
                    summary_fb = (
                        f"[Daily Vertex Budget Cap Reached ({self.settings.max_llm_calls_per_day}"
                        "/day) — Offline Extractive Mode] " + summary_fb.split("] ", 1)[-1]
                    )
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

    async def draft_scn_reply(
        self,
        redacted_notice: str,
        statutory_summary: str,
        clauses: list[RetrievedClause],
    ) -> SynthesisResult:
        """Draft a citation-locked reply to a redacted GST Show Cause Notice."""
        prompt = (
            "Draft a structured legal reply and defense analysis for the following REDACTED "
            "Indian GST Show Cause Notice / Audit Intimation. Use ONLY the provided verified "
            "statutory clauses. Include preliminary objections (limitation / amnesty / "
            "retrospective relief if applicable), merits submissions, and prayer in `summary`, "
            "and ground every statutory point in `claims` with exact `chunk_id` and "
            "`verbatim_quote`.\n\n"
            f"Deterministic Statutory Checks:\n{statutory_summary}\n\n"
            f"Redacted Notice Excerpt:\n{redacted_notice[:3500]}"
        )
        return await self.synthesize_and_verify(query=prompt, clauses=clauses)

    async def close(self) -> None:
        """Close underlying async HTTP client."""
        await self.http.aclose()
