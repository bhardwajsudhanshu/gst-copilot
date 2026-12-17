FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app/src \
    FASTEMBED_CACHE_PATH=/app/.cache/fastembed \
    HF_HOME=/app/.cache/hf \
    TORCH_HOME=/app/.cache/torch

WORKDIR /app

COPY --from=ghcr.io/astral-sh/uv:0.11.19 /uv /usr/local/bin/uv

COPY pyproject.toml uv.lock README.md alembic.ini ./
COPY alembic ./alembic
COPY src ./src

RUN uv sync --frozen --no-dev --no-editable \
    && groupadd -r appuser && useradd -r -g appuser appuser \
    && mkdir -p /app/.cache/fastembed /app/.cache/hf /app/.cache/torch /app/data \
    && chown -R appuser:appuser /app

USER appuser

EXPOSE 8002

CMD [".venv/bin/uvicorn", "gst_copilot.api.main:app", "--host", "0.0.0.0", "--port", "8002"]
