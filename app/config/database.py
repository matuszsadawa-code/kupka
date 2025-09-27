"""
Database configuration and session management for Grid Futures Trader.
"""
import asyncio
from typing import AsyncGenerator, Generator

from sqlalchemy import create_engine, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import declarative_base, sessionmaker, Session
from sqlalchemy.pool import StaticPool

from .settings import get_settings

settings = get_settings()

# Create declarative base
Base = declarative_base()


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """
    Get database session dependency.

    Yields:
        AsyncGenerator[AsyncSession, None]: Async database session for DI.
    """
    async_session = async_sessionmaker(async_engine, expire_on_commit=False)
    async with async_session() as session:
        try:
            yield session
        finally:
            await session.close()

# Database engines
if settings.database_url.startswith("sqlite"):
    # SQLite configuration
    engine = create_engine(
        settings.database_url,
        connect_args={"check_same_thread": False},
        echo=settings.debug,
    )

    # Async SQLite engine
    async_engine = create_async_engine(
        settings.database_url.replace("sqlite://", "sqlite+aiosqlite://"),
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        echo=settings.debug,
    )
else:
    # PostgreSQL configuration
    engine = create_engine(
        settings.database_url, pool_pre_ping=True, echo=settings.debug
    )

    async_engine = create_async_engine(
        settings.database_url, pool_pre_ping=True, echo=settings.debug
    )

# Session makers
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
AsyncSessionLocal = async_sessionmaker(
    async_engine, class_=AsyncSession, expire_on_commit=False
)


async def create_tables() -> None:
    """Create all database tables"""
    async with async_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def drop_tables() -> None:
    """Drop all database tables"""
    async with async_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


async def get_async_session() -> AsyncGenerator[AsyncSession, None]:
    """Get async database session"""
    async with AsyncSessionLocal() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


def get_session() -> Generator[Session, None, None]:
    """Get synchronous database session"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# Remove duplicate functions - they already exist above


class DatabaseManager:
    """Database manager for handling connections and transactions"""

    def __init__(self) -> None:
        self.engine = async_engine
        self.session_maker = AsyncSessionLocal

    async def get_session(self) -> AsyncSession:
        """Get a new database session"""
        session: AsyncSession = self.session_maker()
        return session

    async def close(self) -> None:
        """Close database connections"""
        await self.engine.dispose()

    async def health_check(self) -> bool:
        """Check database health"""
        try:
            async with self.session_maker() as session:
                await session.execute(text("SELECT 1"))
                return True
        except Exception:
            return False

    async def create_tables(self) -> None:
        """Create all tables"""
        await create_tables()

    async def drop_tables(self) -> None:
        """Drop all tables"""
        await drop_tables()


# Global database manager instance
db_manager = DatabaseManager()
