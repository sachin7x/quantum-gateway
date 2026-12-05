"""
Database connection for Quantum Gateway.
"""

from contextlib import asynccontextmanager
from typing import AsyncGenerator, Optional
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import declarative_base
from sqlalchemy import inspect, text
from sqlalchemy.exc import ProgrammingError, OperationalError
import os

from .models import Base

# Database URL from environment
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+asyncpg://quantum:dev_password@localhost:5432/quantum_gateway"
)

# Create async engine
engine = create_async_engine(
    DATABASE_URL,
    echo=os.getenv("SQL_ECHO", "false").lower() == "true",
    pool_size=20,
    max_overflow=10,
    pool_pre_ping=True,
    pool_recycle=3600,
)

# Session factory
async_session_maker = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


async def init_db():
    """Initialize database - create tables if they don't exist."""
    async with engine.begin() as conn:
        # Use create_all with error handling for existing objects
        try:
            await conn.run_sync(Base.metadata.create_all)
        except (ProgrammingError, OperationalError) as e:
            # Ignore "already exists" errors
            error_msg = str(e).lower()
            if "already exists" not in error_msg and "duplicate" not in error_msg:
                raise
            print(f"Warning: Some database objects already exist: {e}")


async def close_db():
    """Close database connections."""
    await engine.dispose()


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Get database session."""
    async with async_session_maker() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()
