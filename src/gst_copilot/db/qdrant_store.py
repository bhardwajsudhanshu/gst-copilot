"""Qdrant hybrid (dense + sparse BM25) vector store with temporal numeric filters."""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from typing import Any

from qdrant_client import AsyncQdrantClient, models

from gst_copilot.config import get_settings

DENSE_VECTOR_NAME = "dense"
SPARSE_VECTOR_NAME = "bm25"


@dataclass(slots=True)
class HybridSearchHit:
    """Single chunk returned from Qdrant RRF hybrid retrieval."""

    chunk_id: str
    score: float
    payload: dict[str, Any]


class QdrantHybridStore:
    """Manages hybrid dense + sparse indexing and bitemporal point-in-time retrieval."""

    def __init__(
        self,
        url: str | None = None,
        collection_name: str | None = None,
        dense_size: int | None = None,
    ) -> None:
        settings = get_settings()
        self.url = url or settings.qdrant_url
        self.collection_name = collection_name or settings.qdrant_collection
        self.dense_size = dense_size or settings.dense_vector_size
        self.client = AsyncQdrantClient(url=self.url, check_compatibility=False)

    async def ensure_collection(self) -> None:
        """Create hybrid collection + scalar quantization + payload indexes if missing."""
        exists = await self.client.collection_exists(self.collection_name)
        if not exists:
            await self.client.create_collection(
                collection_name=self.collection_name,
                vectors_config={
                    DENSE_VECTOR_NAME: models.VectorParams(
                        size=self.dense_size,
                        distance=models.Distance.COSINE,
                    )
                },
                sparse_vectors_config={
                    SPARSE_VECTOR_NAME: models.SparseVectorParams(
                        modifier=models.Modifier.IDF,
                    )
                },
                quantization_config=models.ScalarQuantization(
                    scalar=models.ScalarQuantizationConfig(
                        type=models.ScalarType.INT8,
                        quantile=0.99,
                        always_ram=True,
                    )
                ),
            )

        index_specs: list[tuple[str, models.PayloadSchemaType]] = [
            ("tenant_id", models.PayloadSchemaType.KEYWORD),
            ("doc_id", models.PayloadSchemaType.KEYWORD),
            ("doc_type", models.PayloadSchemaType.KEYWORD),
            ("citation_key", models.PayloadSchemaType.KEYWORD),
            ("is_current", models.PayloadSchemaType.BOOL),
            ("effective_from", models.PayloadSchemaType.INTEGER),
            ("effective_to", models.PayloadSchemaType.INTEGER),
        ]
        for field_name, schema_type in index_specs:
            await self.client.create_payload_index(
                collection_name=self.collection_name,
                field_name=field_name,
                field_schema=schema_type,
            )

    @staticmethod
    def point_id_for_chunk(chunk_id: str) -> str:
        """Deterministic UUID5 so re-indexing the same chunk is idempotent."""
        return str(uuid.uuid5(uuid.NAMESPACE_URL, chunk_id))

    async def upsert_chunks(self, points: list[models.PointStruct]) -> None:
        """Batch upsert hybrid points into Qdrant."""
        if not points:
            return
        await self.client.upsert(
            collection_name=self.collection_name,
            points=points,
            wait=True,
        )

    async def mark_superseded(
        self, chunk_ids: list[str], effective_to_int: int
    ) -> None:
        """Close validity interval on superseded Qdrant chunks without re-embedding."""
        if not chunk_ids:
            return
        point_ids: list[int | str | uuid.UUID] = [
            self.point_id_for_chunk(cid) for cid in chunk_ids
        ]
        await self.client.set_payload(
            collection_name=self.collection_name,
            payload={"effective_to": effective_to_int, "is_current": False},
            points=point_ids,
            wait=True,
        )

    async def backfill_public_tenant(self) -> None:
        """Tag existing Qdrant points missing tenant_id as 'public' without re-embedding."""
        await self.ensure_collection()
        offset = None
        while True:
            points, next_offset = await self.client.scroll(
                collection_name=self.collection_name,
                limit=256,
                offset=offset,
                with_payload=["tenant_id"],
                with_vectors=False,
            )
            missing = [
                p.id for p in points if not (p.payload or {}).get("tenant_id")
            ]
            if missing:
                await self.client.set_payload(
                    collection_name=self.collection_name,
                    payload={"tenant_id": "public"},
                    points=missing,
                    wait=True,
                )
            if next_offset is None:
                break
            offset = next_offset

    @staticmethod
    def _build_filter(
        target_date_int: int | None,
        doc_types: list[str] | None,
        citation_keys: list[str] | None,
        tenant_id: str = "public",
    ) -> models.Filter | None:
        allowed_tenants = ["public"] if tenant_id == "public" else ["public", tenant_id]
        must_conditions: list[models.Condition] = [
            models.FieldCondition(
                key="tenant_id",
                match=models.MatchAny(any=allowed_tenants),
            )
        ]

        if target_date_int is not None:
            must_conditions.append(
                models.FieldCondition(
                    key="effective_from",
                    range=models.Range(lte=target_date_int),
                )
            )
            must_conditions.append(
                models.FieldCondition(
                    key="effective_to",
                    range=models.Range(gte=target_date_int),
                )
            )
        else:
            must_conditions.append(
                models.FieldCondition(
                    key="is_current",
                    match=models.MatchValue(value=True),
                )
            )

        if doc_types:
            must_conditions.append(
                models.FieldCondition(
                    key="doc_type",
                    match=models.MatchAny(any=doc_types),
                )
            )
        if citation_keys:
            must_conditions.append(
                models.FieldCondition(
                    key="citation_key",
                    match=models.MatchAny(any=citation_keys),
                )
            )

        return models.Filter(must=must_conditions) if must_conditions else None

    async def dense_search(
        self,
        dense_vector: list[float],
        target_date_int: int | None = None,
        doc_types: list[str] | None = None,
        citation_keys: list[str] | None = None,
        limit: int = 15,
        tenant_id: str = "public",
    ) -> list[HybridSearchHit]:
        """Run dense-only vector search (used as baseline in retrieval ablations)."""
        query_filter = self._build_filter(target_date_int, doc_types, citation_keys, tenant_id)
        response = await self.client.query_points(
            collection_name=self.collection_name,
            query=dense_vector,
            using=DENSE_VECTOR_NAME,
            query_filter=query_filter,
            limit=limit,
            with_payload=True,
        )
        return [
            HybridSearchHit(
                chunk_id=str((p.payload or {}).get("chunk_id", p.id)),
                score=float(p.score),
                payload=dict(p.payload or {}),
            )
            for p in response.points
        ]

    async def hybrid_search(
        self,
        dense_vector: list[float],
        sparse_indices: list[int],
        sparse_values: list[float],
        target_date_int: int | None = None,
        doc_types: list[str] | None = None,
        citation_keys: list[str] | None = None,
        limit: int = 30,
        tenant_id: str = "public",
    ) -> list[HybridSearchHit]:
        """Run Qdrant RRF fusion over dense + BM25 sparse vectors with temporal filter."""
        query_filter = self._build_filter(target_date_int, doc_types, citation_keys, tenant_id)
        prefetch_limit = max(limit * 2, 40)

        response = await self.client.query_points(
            collection_name=self.collection_name,
            prefetch=[
                models.Prefetch(
                    query=dense_vector,
                    using=DENSE_VECTOR_NAME,
                    filter=query_filter,
                    limit=prefetch_limit,
                ),
                models.Prefetch(
                    query=models.SparseVector(indices=sparse_indices, values=sparse_values),
                    using=SPARSE_VECTOR_NAME,
                    filter=query_filter,
                    limit=prefetch_limit,
                ),
            ],
            query=models.FusionQuery(fusion=models.Fusion.RRF),
            limit=limit,
            with_payload=True,
        )

        hits: list[HybridSearchHit] = []
        for point in response.points:
            payload = dict(point.payload or {})
            hits.append(
                HybridSearchHit(
                    chunk_id=str(payload.get("chunk_id", point.id)),
                    score=float(point.score),
                    payload=payload,
                )
            )
        return hits

    async def close(self) -> None:
        """Close underlying async client."""
        await self.client.close()
