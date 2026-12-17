"""Golden GST retrieval evaluation harness with Dense vs Hybrid vs Rerank ablations."""

from __future__ import annotations

import argparse
import asyncio
import json
import math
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


def exact_mcnemar_pvalue(baseline_hits: list[bool], candidate_hits: list[bool]) -> dict[str, Any]:
    """Compute exact two-sided McNemar test over paired hit outcomes."""
    b = sum(1 for a, c in zip(baseline_hits, candidate_hits, strict=True) if a and not c)
    c = sum(1 for a, c_hit in zip(baseline_hits, candidate_hits, strict=True) if not a and c_hit)
    n = b + c
    if n == 0:
        return {"b_only_baseline": 0, "c_only_candidate": 0, "p_value": 1.0}

    tail = min(b, c)
    p_one_side = sum(math.comb(n, k) for k in range(tail + 1)) * (0.5**n)
    p_value = min(1.0, 2.0 * p_one_side)
    return {
        "b_only_baseline": b,
        "c_only_candidate": c,
        "p_value": round(p_value, 4),
    }


async def run_eval(
    dataset_path: Path,
    top_k: int = 6,
    mode: str = "hybrid_rerank",
) -> dict[str, Any]:
    """Run golden GST queries under a specific retrieval mode and compute metrics."""
    rows = [
        json.loads(line)
        for line in dataset_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    searcher = GSTHybridSearcher(redis_client=None)

    recalls: list[float] = []
    hits_bool: list[bool] = []
    mrrs: list[float] = []
    latencies: list[float] = []
    details: list[dict[str, Any]] = []

    try:
        for row in rows:
            qid = row["id"]
            query = row["query"]
            expected = set(row["expected_citations"])
            res = await searcher.search(query=query, top_k=top_k, mode=mode, use_cache=False)

            returned_keys = [c.citation_key for c in res.clauses]
            hit = any(k in expected for k in returned_keys)
            rr = 0.0
            for rank, key in enumerate(returned_keys, start=1):
                if key in expected:
                    rr = 1.0 / rank
                    break

            recalls.append(1.0 if hit else 0.0)
            hits_bool.append(hit)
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
        "mode": mode,
        "count": len(rows),
        f"recall@{top_k}": round(sum(recalls) / len(recalls), 3) if recalls else 0.0,
        f"mrr@{top_k}": round(sum(mrrs) / len(mrrs), 3) if mrrs else 0.0,
        "p50_ms": round(statistics.median(latencies), 2) if latencies else 0.0,
        "p95_ms": _percentile(latencies, 95.0),
        "hits_bool": hits_bool,
        "details": details,
    }


async def run_ablation(dataset_path: Path, top_k: int = 6) -> dict[str, Any]:
    """Compare dense_only vs hybrid_rrf vs hybrid_rerank vs adaptive with McNemar tests."""
    dense = await run_eval(dataset_path, top_k=top_k, mode="dense_only")
    hybrid = await run_eval(dataset_path, top_k=top_k, mode="hybrid_rrf")
    rerank = await run_eval(dataset_path, top_k=top_k, mode="hybrid_rerank")
    adaptive = await run_eval(dataset_path, top_k=top_k, mode="adaptive")

    return {
        "dataset": str(dataset_path),
        "top_k": top_k,
        "modes": {
            "dense_only": {
                k: v for k, v in dense.items() if k not in ("details", "hits_bool")
            },
            "hybrid_rrf": {
                k: v for k, v in hybrid.items() if k not in ("details", "hits_bool")
            },
            "hybrid_rerank": {
                k: v for k, v in rerank.items() if k not in ("details", "hits_bool")
            },
            "adaptive": {
                k: v for k, v in adaptive.items() if k not in ("details", "hits_bool")
            },
        },
        "mcnemar_dense_vs_adaptive": exact_mcnemar_pvalue(
            dense["hits_bool"], adaptive["hits_bool"]
        ),
        "mrr_delta_adaptive_vs_dense": round(
            adaptive[f"mrr@{top_k}"] - dense[f"mrr@{top_k}"], 4
        ),
    }


def _cli() -> None:
    parser = argparse.ArgumentParser(description="Run golden GST retrieval evaluation.")
    parser.add_argument(
        "--dataset",
        type=Path,
        default=Path("evals/gst_golden_30.jsonl"),
    )
    parser.add_argument("--top-k", type=int, default=6)
    parser.add_argument(
        "--mode",
        default="adaptive",
        choices=["adaptive", "dense_only", "hybrid_rrf", "hybrid_rerank"],
    )
    parser.add_argument("--ablation", action="store_true", help="Run 3-way ablation benchmark")
    args = parser.parse_args()

    if args.ablation:
        report = asyncio.run(run_ablation(args.dataset, top_k=args.top_k))
        print(json.dumps(report, indent=2))
        return

    summary = asyncio.run(run_eval(args.dataset, top_k=args.top_k, mode=args.mode))
    print(
        json.dumps(
            {k: v for k, v in summary.items() if k not in ("details", "hits_bool")},
            indent=2,
        )
    )
    for item in summary["details"]:
        mark = "PASS" if item["hit"] else "MISS"
        print(
            f"  [{mark}] {item['id']} rr={item['rr']} {item['total_ms']}ms "
            f"expected={item['expected']} got={item['top_3']}"
        )


if __name__ == "__main__":
    _cli()
