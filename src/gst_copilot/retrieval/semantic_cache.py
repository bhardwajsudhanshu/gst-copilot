"""Redis-backed vectorized semantic query cache with legal citation-key safety."""

from __future__ import annotations

import json
from typing import Any

import numpy as np
from redis.asyncio import Redis


def _cosine_similarity(vec_a: np.ndarray, matrix_b: np.ndarray) -> np.ndarray:
    """Compute vectorized cosine similarities between a 1D vector and a 2D matrix."""
    norm_a = float(np.linalg.norm(vec_a))
    if norm_a == 0.0:
        return np.zeros(matrix_b.shape[0], dtype=np.float32)
    norms_b = np.linalg.norm(matrix_b, axis=1)
    denom = np.where(norms_b == 0.0, 1.0, norms_b * norm_a)
    return (matrix_b @ vec_a) / denom


class SemanticQueryCache:
    """Sub-millisecond cosine cache over Redis 7 with strict citation_key + date scoping."""

    def __init__(
        self,
        redis_client: Redis | None,
        similarity_threshold: float = 0.96,
        max_entries_per_bucket: int = 100,
        ttl_seconds: int = 3600,
    ) -> None:
        self.redis = redis_client
        self.similarity_threshold = similarity_threshold
        self.max_entries_per_bucket = max_entries_per_bucket
        self.ttl_seconds = ttl_seconds

    @staticmethod
    def _bucket_key(
        target_date_int: int | None,
        citation_keys: list[str],
        top_k: int,
        tenant_id: str = "public",
    ) -> str:
        # Guardrail: partition by tenant_id, target date, and citations to prevent leakage
        cits = ",".join(sorted(citation_keys)) if citation_keys else "none"
        return f"gst:semcache:v1:{tenant_id}:{target_date_int or 'current'}:{cits}:{top_k}"

    async def lookup(
        self,
        dense_vector: list[float],
        target_date_int: int | None,
        citation_keys: list[str],
        top_k: int,
        tenant_id: str = "public",
    ) -> tuple[list[dict[str, Any]] | None, float]:
        """Return cached clauses if cosine >= threshold inside the matching legal scope."""
        if self.redis is None or not dense_vector:
            return None, 0.0

        bucket = self._bucket_key(target_date_int, citation_keys, top_k, tenant_id)
        raw_items = await self.redis.lrange(bucket, 0, self.max_entries_per_bucket - 1)
        if not raw_items:
            return None, 0.0

        entries = [json.loads(item) for item in raw_items]
        matrix = np.asarray([e["vec"] for e in entries], dtype=np.float32)
        q_vec = np.asarray(dense_vector, dtype=np.float32)
        sims = _cosine_similarity(q_vec, matrix)
        best_idx = int(np.argmax(sims))
        best_sim = float(sims[best_idx])
        if best_sim >= self.similarity_threshold:
            return list(entries[best_idx]["clauses"]), round(best_sim, 4)
        return None, round(best_sim, 4)

    async def store(
        self,
        dense_vector: list[float],
        target_date_int: int | None,
        citation_keys: list[str],
        top_k: int,
        clauses: list[dict[str, Any]],
        tenant_id: str = "public",
    ) -> None:
        """Push a new query vector + clauses into the bounded Redis semantic cache."""
        if self.redis is None or not clauses or not dense_vector:
            return
        bucket = self._bucket_key(target_date_int, citation_keys, top_k, tenant_id)
        payload = json.dumps({"vec": dense_vector, "clauses": clauses})
        await self.redis.lpush(bucket, payload)
        await self.redis.ltrim(bucket, 0, self.max_entries_per_bucket - 1)
        await self.redis.expire(bucket, self.ttl_seconds)

    async def invalidate_all(self) -> int:
        """Clear exact and semantic search caches after a bitemporal amendment update."""
        if self.redis is None:
            return 0
        deleted = 0
        for pattern in ("gst:search:v1:*", "gst:semcache:v1:*", "gst:ask:v1:*"):
            keys = [k async for k in self.redis.scan_iter(match=pattern)]
            if keys:
                deleted += int(await self.redis.delete(*keys))
        return deleted
