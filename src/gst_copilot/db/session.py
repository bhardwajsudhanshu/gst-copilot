"""Async SQLAlchemy engine, session management, and PostgreSQL RLS tenant binding."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from functools import lru_cache

from sqlalchemy import text
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from gst_copilot.config import get_settings


@lru_cache(maxsize=1)
def get_engine() -> AsyncEngine:
    """Create singleton async SQLAlchemy engine."""
    settings = get_settings()
    return create_async_engine(
        settings.database_url,
        echo=False,
        pool_size=10,
        max_overflow=20,
        pool_pre_ping=True,
    )


@lru_cache(maxsize=1)
def get_session_factory() -> async_sessionmaker[AsyncSession]:
    """Return singleton async sessionmaker."""
    return async_sessionmaker(get_engine(), expire_on_commit=False, class_=AsyncSession)


async def set_session_tenant(session: AsyncSession, tenant_id: str) -> None:
    """Drop to NOBYPASSRLS role and bind session-local app.current_tenant for RLS."""
    await session.execute(text("SET LOCAL ROLE gst_app_user"))
    await session.execute(
        text("SELECT set_config('app.current_tenant', :tid, true)"),
        {"tid": tenant_id},
    )


@asynccontextmanager
async def tenant_session(tenant_id: str = "public") -> AsyncIterator[AsyncSession]:
    """Open an async session with PostgreSQL RLS tenant context bound inside transaction."""
    factory = get_session_factory()
    async with factory() as session, session.begin():
        await set_session_tenant(session, tenant_id)
        yield session


async def get_async_session() -> AsyncIterator[AsyncSession]:
    """FastAPI dependency yielding an async database session."""
    factory = get_session_factory()
    async with factory() as session:
        yield session
