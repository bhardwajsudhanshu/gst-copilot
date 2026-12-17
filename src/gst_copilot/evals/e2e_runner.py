"""End-to-end Vertex AI Gemini grounding & out-of-scope refusal evaluation runner."""

from __future__ import annotations

import argparse
import asyncio
import json
import statistics
from pathlib import Path
from typing import Any

from redis.asyncio import Redis

from gst_copilot.config import get_settings
from gst_copilot.llm.client import GeminiSynthesisClient
from gst_copilot.retrieval.search import GSTHybridSearcher


def summarize_e2e_results(results: list[dict[str, Any]]) -> dict[str, Any]:
    """Compute in-scope grounding precision, out-of-scope refusal rate, and latencies."""
    in_scope = [r for r in results if r["scope"] == "in_scope"]
    out_scope = [r for r in results if r["scope"] == "out_of_scope"]

    in_grounded = sum(
        1
        for r in in_scope
        if (not r["insufficient_source"]) and r["verified_claims"] >= 1 and r["citation_hit"]
    )
    oos_refused = sum(
        1 for r in out_scope if r["insufficient_source"] and r["verified_claims"] == 0
    )
    ratios = [r["grounded_ratio"] for r in in_scope if r["verified_claims"] > 0]
    latencies = [r["total_ms"] for r in results]

    return {
        "total_queries": len(results),
        "in_scope_count": len(in_scope),
        "in_scope_grounded_rate": round(in_grounded / len(in_scope), 3) if in_scope else 0.0,
        "mean_grounded_ratio": round(sum(ratios) / len(ratios), 3) if ratios else 0.0,
        "out_of_scope_count": len(out_scope),
        "out_of_scope_refusal_rate": (
            round(oos_refused / len(out_scope), 3) if out_scope else 0.0
        ),
        "p50_ms": round(statistics.median(latencies), 2) if latencies else 0.0,
    }


async def run_e2e_eval(dataset_path: Path, top_k: int = 4) -> dict[str, Any]:
    """Run live /ask flow across in-scope GST and out-of-scope refusal test queries."""
    rows = [
        json.loads(line)
        for line in dataset_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    settings = get_settings()
    redis_client: Redis | None = None
    try:
        redis_client = Redis.from_url(settings.redis_url, decode_responses=True)
        await redis_client.ping()
    except Exception:
        redis_client = None

    searcher = GSTHybridSearcher(redis_client=redis_client)
    synthesizer = GeminiSynthesisClient(redis_client=redis_client)
    details: list[dict[str, Any]] = []

    try:
        for row in rows:
            ret = await searcher.search(query=row["query"], top_k=top_k, use_cache=False)
            synth = await synthesizer.synthesize_and_verify(
                query=row["query"], clauses=ret.clauses
            )
            expected = set(row.get("expected_citations", []))
            returned_keys = {c.citation_key for c in ret.clauses}
            citation_hit = bool(expected & returned_keys) if expected else True
            total_ms = round(
                float(ret.latency_ms.get("total_ms", 0.0)) + synth.llm_ms + synth.verify_ms,
                2,
            )
            details.append(
                {
                    "id": row["id"],
                    "scope": row["scope"],
                    "model_used": synth.model_used,
                    "insufficient_source": synth.answer.insufficient_source,
                    "verified_claims": len(synth.answer.claims),
                    "rejected_claims": synth.answer.rejected_count,
                    "grounded_ratio": synth.answer.grounded_ratio,
                    "citation_hit": citation_hit,
                    "total_ms": total_ms,
                }
            )
    finally:
        await synthesizer.close()
        await searcher.close()
        if redis_client is not None:
            await redis_client.aclose()

    summary = summarize_e2e_results(details)
    summary["details"] = details
    return summary


def _cli() -> None:
    parser = argparse.ArgumentParser(description="Run E2E Vertex AI grounding & refusal eval.")
    parser.add_argument(
        "--dataset",
        type=Path,
        default=Path("evals/gst_e2e_grounding_16.jsonl"),
    )
    parser.add_argument("--top-k", type=int, default=4)
    args = parser.parse_args()

    res = asyncio.run(run_e2e_eval(args.dataset, top_k=args.top_k))
    print(json.dumps({k: v for k, v in res.items() if k != "details"}, indent=2))
    for d in res["details"]:
        print(
            f"  [{d['id']}] scope={d['scope']} model={d['model_used']} "
            f"insufficient={d['insufficient_source']} claims={d['verified_claims']} "
            f"rejected={d['rejected_claims']} hit={d['citation_hit']} {d['total_ms']}ms"
        )


if __name__ == "__main__":
    _cli()
