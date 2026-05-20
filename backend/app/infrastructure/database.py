"""Async SQLAlchemy engine and session factory."""

# 3rd party imports
from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

# local imports
from app.core.config import get_settings

_engine = None
_AsyncSessionLocal = None


def _get_engine():
    """Return or create the shared async SQLAlchemy engine."""
    global _engine
    if _engine is None:
        _engine = create_async_engine(
            get_settings().database_url, echo=False, pool_pre_ping=True
        )
    return _engine


def _get_session_factory():
    """Return or create the shared async session factory."""
    global _AsyncSessionLocal
    if _AsyncSessionLocal is None:
        _AsyncSessionLocal = async_sessionmaker(_get_engine(), expire_on_commit=False)
    return _AsyncSessionLocal


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Yield a fresh async database session per request."""
    async with _get_session_factory()() as session:
        yield session
