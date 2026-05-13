"""
Database connection setup for HookForge.

Design decisions:
  - asyncpg driver for non-blocking I/O — critical for FastAPI's async model
  - pool_size=10, max_overflow=20 — caps concurrent connections at 30,
    preventing connection exhaustion under Celery worker concurrency
  - expire_on_commit=False — avoids lazy-load errors after commit in async
    context where the ORM session is closed before attributes are accessed
"""

import os

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL: str = os.environ["DATABASE_URL"]

# Engine: shared across the process — never create per-request
engine = create_async_engine(
    DATABASE_URL,
    pool_size=10,        # base connections kept alive in the pool
    max_overflow=20,     # extra connections allowed above pool_size under burst load
    echo=False,          # set True locally to log every SQL statement
)

# Session factory — call AsyncSessionLocal() to get a new session
AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


async def get_db() -> AsyncSession:
    """
    FastAPI dependency that yields an async DB session.

    Usage:
        async def my_endpoint(db: AsyncSession = Depends(get_db)):
            ...

    The session is automatically closed (and connection returned to pool)
    after the request completes, whether it succeeds or raises an exception.
    """
    async with AsyncSessionLocal() as session:
        yield session
