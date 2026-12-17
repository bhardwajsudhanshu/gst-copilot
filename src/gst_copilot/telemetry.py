"""OpenTelemetry setup and in-memory ring-buffer latency/grounding metrics collector."""

from __future__ import annotations

import os
from collections import deque
from dataclasses import dataclass, field
from typing import Any

from opentelemetry import trace
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor, ConsoleSpanExporter


def _percentile(values: list[float], pct: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    idx = min(len(ordered) - 1, max(0, round((pct / 100.0) * (len(ordered) - 1))))
    return round(ordered[idx], 2)


@dataclass(slots=True)
class RequestMetric:
    """Single query execution telemetry snapshot."""

    endpoint: str
    cache_tier: str
    total_ms: float
    stages_ms: dict[str, float]
    grounded_ratio: float | None = None
    model_used: str = ""


@dataclass
class MetricsCollector:
    """Rolling ring-buffer aggregator powering GET /metrics."""

    max_samples: int = 500
    _samples: deque[RequestMetric] = field(default_factory=lambda: deque(maxlen=500))

    def record(self, metric: RequestMetric) -> None:
        """Append a completed request telemetry record."""
        self._samples.append(metric)

    def snapshot(self) -> dict[str, Any]:
        """Compute p50/p95 latencies, cache hit rate, and grounding averages."""
        items = list(self._samples)
        total = len(items)
        if total == 0:
            return {
                "requests_recorded": 0,
                "cache_hit_rate": 0.0,
                "cache_breakdown": {"exact": 0, "semantic": 0, "miss": 0},
                "total_p50_ms": 0.0,
                "total_p95_ms": 0.0,
                "stage_p50_ms": {},
                "avg_grounded_ratio": None,
            }

        totals = [m.total_ms for m in items]
        breakdown = {"exact": 0, "semantic": 0, "miss": 0}
        stage_buckets: dict[str, list[float]] = {}
        grounding_scores: list[float] = []

        for m in items:
            breakdown[m.cache_tier] = breakdown.get(m.cache_tier, 0) + 1
            for stage, val in m.stages_ms.items():
                if stage != "total_ms":
                    stage_buckets.setdefault(stage, []).append(val)
            if m.grounded_ratio is not None:
                grounding_scores.append(m.grounded_ratio)

        hits = breakdown.get("exact", 0) + breakdown.get("semantic", 0)
        return {
            "requests_recorded": total,
            "cache_hit_rate": round(hits / total, 3),
            "cache_breakdown": breakdown,
            "total_p50_ms": _percentile(totals, 50.0),
            "total_p95_ms": _percentile(totals, 95.0),
            "stage_p50_ms": {
                stage: _percentile(vals, 50.0) for stage, vals in sorted(stage_buckets.items())
            },
            "avg_grounded_ratio": (
                round(sum(grounding_scores) / len(grounding_scores), 3)
                if grounding_scores
                else None
            ),
        }


_METRICS = MetricsCollector()
_OTEL_INITIALIZED = False


def get_metrics_collector() -> MetricsCollector:
    """Return global in-process metrics ring buffer."""
    return _METRICS


def init_otel() -> None:
    """Initialize OpenTelemetry TracerProvider once."""
    global _OTEL_INITIALIZED
    if _OTEL_INITIALIZED:
        return
    provider = TracerProvider(resource=Resource.create({"service.name": "gst-copilot"}))
    if os.environ.get("OTEL_CONSOLE_EXPORT", "").lower() == "true":
        provider.add_span_processor(BatchSpanProcessor(ConsoleSpanExporter()))
    trace.set_tracer_provider(provider)
    _OTEL_INITIALIZED = True
