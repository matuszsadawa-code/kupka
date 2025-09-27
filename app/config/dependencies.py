"""
Dependency injection configuration
"""
from functools import lru_cache
from typing import AsyncGenerator

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from ..core.application.services.strategy_service import StrategyService
from ..core.domain.services.grid_calculator import GridCalculatorService
from ..infrastructure.persistence.strategy_repository_impl import (
    SQLAlchemyStrategyRepository,
)
from .database import get_async_session


# Database dependencies
async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Get database session"""
    async for session in get_async_session():
        yield session


# Repository dependencies
async def get_strategy_repository(
    db: AsyncSession = Depends(get_db),
) -> SQLAlchemyStrategyRepository:
    """Get strategy repository instance"""
    return SQLAlchemyStrategyRepository(db)


# Service dependencies
@lru_cache()
def get_grid_calculator_service() -> GridCalculatorService:
    """Get grid calculator service instance"""
    return GridCalculatorService()


async def get_strategy_service(
    strategy_repo: SQLAlchemyStrategyRepository = Depends(get_strategy_repository),
    grid_calculator: GridCalculatorService = Depends(get_grid_calculator_service),
) -> StrategyService:
    """Get strategy service instance"""
    return StrategyService(
        strategy_repository=strategy_repo, grid_calculator=grid_calculator
    )


# Exchange service dependency (placeholder)
async def get_exchange_service() -> None:
    """Get exchange service instance"""
    # This would return the actual exchange service implementation
    # For now, returning None as placeholder
    return None


# Import Depends after defining functions to avoid circular imports
from fastapi import Depends
