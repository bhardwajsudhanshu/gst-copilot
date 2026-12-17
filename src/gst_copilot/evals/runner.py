"""Golden GST retrieval evaluation harness measuring Recall@k, MRR, and p50/p95 latency."""

from __future__ import annotations

import argparse
import asyncio
import json
import statistics
from pathlib import Path
from typing import Any

from gst_copilot.retrieval.search import GSTHybridSearcher


def _percentile(values: list[float], pct: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    idx = min(len(ordered) - 1, max(0, round((pct / 100.0) * (len(ordered) - 1))))
    return round(ordered[idx], 2)


async def run_eval(dataset_path: Path, top_k: int = 6) -> dict[str, Any]:
    """Run golden GST queries against Qdrant + ONNX reranker and compute retrieval metrics."""
    rows = [
        json.loads(line)
        for line in dataset_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    searcher = GSTHybridSearcher(redis_client=None)

    recalls: list[float] = []
    mrrs: list[float] = []
    latencies: list[float] = []
    details: list[dict[str, Any]] = []

    try:
        for row in rows:
            qid = row["id"]
            query = row["query"]
            expected = set(row["expected_citations"])
            res = await searcher.search(query=query, top_k=top_k)

            returned_keys = [c.citation_key for c in res.clauses]
            hit = any(k in expected for k in returned_keys)
            rr = 0.0
            for rank, key in enumerate(returned_keys, start=1):
                if key in expected:
                    rr = 1.0 / rank
                    break

            recalls.append(1.0 if hit else 0.0)
            mrrs.append(rr)
            total_ms = float(res.latency_ms.get("total_ms", 0.0))
            latencies.append(total_ms)
            details.append(
                {
                    "id": qid,
                    "hit": hit,
                    "rr": round(rr, 3),
                    "expected": sorted(expected),
                    "top_3": returned_keys[:3],
                    "total_ms": total_ms,
                }
            )
    finally:
        await searcher.close()

    return {
        "count": len(rows),
        f"recall@{top_k}": round(sum(recalls) / len(recalls), 3) if recalls else 0.0,
        f"mrr@{top_k}": round(sum(mrrs) / len(mrrs), 3) if mrrs else 0.0,
        "p50_ms": round(statistics.median(latencies), 2) if latencies else 0.0,
        "p95_ms": _percentile(latencies, 95.0),
        "details": details,
    }


def _cli() -> None:
    parser = argparse.ArgumentParser(description="Run golden GST retrieval evaluation.")
    parser.add_argument(
        "--dataset",
        type=Path,
        default=Path("evals/gst_golden_15.jsonl"),
    )
    parser.add_argument("--top-k", type=int, default=6)
    args = parser.parse_args()

    summary = asyncio.run(run_eval(args.dataset, top_k=args.top_k))
    print(json.dumps({k: v for k, v in summary.items() if k != "details"}, indent=2))
    for item in summary["details"]:
        mark = "PASS" if item["hit"] else "MISS"
        print(
            f"  [{mark}] {item['id']} rr={item['rr']} {item['total_ms']}ms "
            f"expected={item['expected']} got={item['top_3']}"
        )


if __name__ == "__main__":
    _cli()
