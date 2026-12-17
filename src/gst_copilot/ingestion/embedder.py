"""ONNX Runtime / FastEmbed dense, sparse BM25, and cross-encoder reranker wrapper."""

from __future__ import annotations

import contextlib
import os
from collections.abc import Callable
from dataclasses import dataclass
from functools import lru_cache

import onnxruntime as ort
from fastembed import SparseTextEmbedding, TextEmbedding
from fastembed.rerank.cross_encoder import TextCrossEncoder

from gst_copilot.config import get_settings


@dataclass(slots=True)
class SparseVectorData:
    """Sparse token indices and weights compatible with Qdrant SparseVector."""

    indices: list[int]
    values: list[float]


def detect_onnx_providers(prefer_gpu: bool = True) -> list[str]:
    """Select CUDAExecutionProvider when available, falling back cleanly to CPU."""
    if prefer_gpu and hasattr(ort, "preload_dlls"):
        with contextlib.suppress(Exception):
            ort.preload_dlls()
    available = ort.get_available_providers()
    if prefer_gpu and "CUDAExecutionProvider" in available:
        return ["CUDAExecutionProvider", "CPUExecutionProvider"]
    return ["CPUExecutionProvider"]


class LocalHybridEmbedder:
    """Runs ONNX dense embeddings, BM25 sparse vectors, and cross-encoder reranking locally."""

    def __init__(self) -> None:
        settings = get_settings()
        self.batch_size = settings.embedding_batch_size
        self.cpu_threads = os.cpu_count() or 4
        self.providers = detect_onnx_providers(prefer_gpu=settings.use_gpu_if_available)
        self._cache_dir = str(settings.fastembed_cache_path)
        self._reranker_name = settings.reranker_model

        self._dense = self._init_dense_with_warmup(settings.dense_embedding_model)
        self._sparse = SparseTextEmbedding(
            model_name=settings.sparse_embedding_model,
            cache_dir=self._cache_dir,
        )
        self._reranker: TextCrossEncoder | None = None

    def warmup(self) -> None:
        """Eagerly load lazy ONNX components so the first request hits warm memory."""
        self._get_reranker()

    def _init_dense_with_warmup(self, model_name: str) -> TextEmbedding:
        """Load dense ONNX encoder and verify execution works (catches Pascal cuDNN mismatches)."""
        for providers in (self.providers, ["CPUExecutionProvider"]):
            try:
                model = TextEmbedding(
                    model_name=model_name,
                    cache_dir=self._cache_dir,
                    providers=providers,
                    threads=self.cpu_threads,
                )
                _ = next(iter(model.query_embed("gst warmup")))
                self.providers = providers
                return model
            except Exception:
                continue
        raise RuntimeError(f"Failed to initialize dense embedding model: {model_name}")

    def _get_reranker(self) -> TextCrossEncoder:
        """Lazy-load cross-encoder reranker and validate execution."""
        if self._reranker is None:
            for providers in (self.providers, ["CPUExecutionProvider"]):
                try:
                    model = TextCrossEncoder(
                        model_name=self._reranker_name,
                        cache_dir=self._cache_dir,
                        providers=providers,
                        threads=self.cpu_threads,
                    )
                    _ = list(model.rerank("gst warmup", ["warmup clause"]))
                    self._reranker = model
                    return self._reranker
                except Exception:
                    continue
            raise RuntimeError(f"Failed to initialize reranker model: {self._reranker_name}")
        return self._reranker

    def embed_documents(
        self,
        texts: list[str],
        progress_cb: Callable[[int, int], None] | None = None,
    ) -> tuple[list[list[float]], list[SparseVectorData]]:
        """Encode documents into dense + BM25 sparse vectors in bounded batches."""
        if not texts:
            return [], []
        dense_vecs: list[list[float]] = []
        sparse_vecs: list[SparseVectorData] = []
        total = len(texts)
        step = max(self.batch_size * 4, 32)

        for start in range(0, total, step):
            batch = texts[start : start + step]
            dense_vecs.extend(
                vec.tolist() for vec in self._dense.embed(batch, batch_size=self.batch_size)
            )
            sparse_vecs.extend(
                SparseVectorData(indices=sv.indices.tolist(), values=sv.values.tolist())
                for sv in self._sparse.embed(batch, batch_size=self.batch_size)
            )
            if progress_cb is not None:
                progress_cb(min(start + len(batch), total), total)
        return dense_vecs, sparse_vecs

    def embed_query(self, query: str) -> tuple[list[float], SparseVectorData]:
        """Encode a single compliance query into dense + BM25 sparse representations."""
        dense_vec = next(iter(self._dense.query_embed(query))).tolist()
        sparse_raw = next(iter(self._sparse.query_embed(query)))
        return dense_vec, SparseVectorData(
            indices=sparse_raw.indices.tolist(),
            values=sparse_raw.values.tolist(),
        )

    def rerank(self, query: str, documents: list[str]) -> list[float]:
        """Score (query, document) pairs using local ONNX cross-encoder."""
        if not documents:
            return []
        reranker = self._get_reranker()
        scores = reranker.rerank(query, documents, batch_size=self.batch_size)
        return [float(score) for score in scores]


@lru_cache(maxsize=1)
def get_embedder() -> LocalHybridEmbedder:
    """Singleton local ONNX hybrid embedder and reranker."""
    return LocalHybridEmbedder()
