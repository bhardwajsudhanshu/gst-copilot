"""Application settings with strict F: drive cache and data path pinning."""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Typed configuration loaded from environment variables and .env."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_env: str = Field(default="development")
    log_level: str = Field(default="INFO")

    # Storage and cache paths pinned to F: to avoid consuming C: drive space
    data_dir: Path = Field(default=Path("F:/projects/gst-copilot/data"))
    raw_pdf_dir: Path = Field(default=Path("F:/projects/gst-copilot/data/raw_pdfs"))
    fastembed_cache_path: Path = Field(default=Path("F:/projects/gst-copilot/.cache/fastembed"))
    hf_home: Path = Field(default=Path("F:/.hf-cache"))
    torch_home: Path = Field(default=Path("F:/projects/gst-copilot/.cache/torch"))

    # PostgreSQL
    database_url: str = Field(
        default="postgresql+asyncpg://gst_admin:gst_local_dev_pw@localhost:5434/gst_copilot"
    )

    # Qdrant
    qdrant_url: str = Field(default="http://localhost:6335")
    qdrant_collection: str = Field(default="gst_chunks")

    # Redis
    redis_url: str = Field(default="redis://localhost:6381/0")
    cache_ttl_seconds: int = Field(default=3600)

    # Local ONNX / GTX 1050 Ti models
    dense_embedding_model: str = Field(default="BAAI/bge-base-en-v1.5")
    dense_vector_size: int = Field(default=768)
    sparse_embedding_model: str = Field(default="Qdrant/bm25")
    reranker_model: str = Field(default="Xenova/ms-marco-MiniLM-L-6-v2")
    embedding_batch_size: int = Field(default=8)
    use_gpu_if_available: bool = Field(default=True)

    # LLM provider (Vertex AI Gemini via GCP project service account JSON)
    llm_provider: str = Field(default="vertex_ai")
    gemini_model: str = Field(default="gemini-2.5-flash")
    gcp_credentials_json: Path | None = Field(
        default=Path("F:/projects/gst-copilot/credentials/gcp-service-account.json")
    )
    gcp_project_id: str = Field(default="")
    gcp_location: str = Field(default="asia-south1")
    max_llm_calls_per_day: int = Field(default=100, ge=0, le=100000)

    # Multi-tenant auth & security
    auth_required: bool = Field(default=False)
    jwt_secret: str = Field(default="dev-gst-copilot-change-in-production")

    def resolve_credentials_path(self) -> Path | None:
        """Locate the GCP service account JSON file via config, env, or credentials/ dir."""
        candidates: list[Path] = []
        if self.gcp_credentials_json is not None:
            candidates.append(self.gcp_credentials_json)
        env_gac = os.environ.get("GOOGLE_APPLICATION_CREDENTIALS", "").strip()
        if env_gac:
            candidates.append(Path(env_gac))
        creds_dir = self.data_dir.parent / "credentials"
        if creds_dir.exists():
            candidates.extend(sorted(creds_dir.glob("*.json")))

        for cand in candidates:
            if cand.is_file():
                return cand
        return None

    def enforce_cache_env(self) -> None:
        """Ensure third-party ML libraries write caches strictly to F:."""
        for path in (self.data_dir, self.raw_pdf_dir, self.fastembed_cache_path, self.torch_home):
            path.mkdir(parents=True, exist_ok=True)
        os.environ["FASTEMBED_CACHE_PATH"] = str(self.fastembed_cache_path)
        os.environ["HF_HOME"] = str(self.hf_home)
        os.environ["TORCH_HOME"] = str(self.torch_home)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached settings instance and enforce cache paths."""
    settings = Settings()
    settings.enforce_cache_env()
    return settings
