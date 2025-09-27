"""
SQLAlchemy implementation of Strategy repository
"""
from typing import List, Optional

from sqlalchemy import and_, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from ...core.domain.entities.strategy import Strategy, StrategyStatus
from ...core.domain.repositories.strategy_repository import StrategyRepository
from .mappers.strategy_mapper import StrategyMapper
from .models.strategy import Strategy as StrategyModel


class SQLAlchemyStrategyRepository(StrategyRepository):
    """SQLAlchemy implementation of StrategyRepository"""

    def __init__(self, session: AsyncSession):
        self.session = session
        self.mapper = StrategyMapper()

    async def save(self, strategy: Strategy) -> Strategy:
        """Save strategy to database"""

        if strategy.id:
            # Update existing
            stmt = select(StrategyModel).where(StrategyModel.id == strategy.id)
            result = await self.session.execute(stmt)
            model = result.scalar_one_or_none()

            if not model:
                raise ValueError(f"Strategy with id {strategy.id} not found")

            # Update model from entity
            self.mapper.update_model_from_entity(model, strategy)
        else:
            # Create new
            model = self.mapper.entity_to_model(strategy)
            self.session.add(model)

        await self.session.flush()
        await self.session.refresh(model)

        return self.mapper.model_to_entity(model)

    async def get_by_id(self, strategy_id: int) -> Optional[Strategy]:
        """Get strategy by ID"""

        stmt = (
            select(StrategyModel)
            .options(selectinload(StrategyModel.grid_orders))
            .where(StrategyModel.id == strategy_id)
        )

        result = await self.session.execute(stmt)
        model = result.scalar_one_or_none()

        if not model:
            return None

        return self.mapper.model_to_entity(model)

    async def get_by_name(self, name: str) -> Optional[Strategy]:
        """Get strategy by name"""

        stmt = (
            select(StrategyModel)
            .options(selectinload(StrategyModel.grid_orders))
            .where(StrategyModel.name == name)
        )

        result = await self.session.execute(stmt)
        model = result.scalar_one_or_none()

        if not model:
            return None

        return self.mapper.model_to_entity(model)

    async def get_all(
        self,
        status: Optional[StrategyStatus] = None,
        symbol: Optional[str] = None,
        limit: Optional[int] = None,
        offset: Optional[int] = None,
    ) -> List[Strategy]:
        """Get strategies with optional filters"""

        stmt = select(StrategyModel).options(selectinload(StrategyModel.grid_orders))

        # Apply filters
        conditions = []
        if status:
            conditions.append(StrategyModel.status == status.value)  # type: ignore
        if symbol:
            conditions.append(StrategyModel.symbol == symbol)  # type: ignore

        if conditions:
            stmt = stmt.where(and_(*conditions))  # type: ignore

        # Apply pagination
        if offset:
            stmt = stmt.offset(offset)
        if limit:
            stmt = stmt.limit(limit)

        # Order by created_at desc
        stmt = stmt.order_by(StrategyModel.created_at.desc())

        result = await self.session.execute(stmt)
        models = result.scalars().all()

        return [self.mapper.model_to_entity(model) for model in models]

    async def delete(self, strategy_id: int) -> bool:
        """Delete strategy by ID"""

        stmt = select(StrategyModel).where(StrategyModel.id == strategy_id)
        result = await self.session.execute(stmt)
        model = result.scalar_one_or_none()

        if not model:
            return False

        await self.session.delete(model)
        return True

    async def count(
        self, status: Optional[StrategyStatus] = None, symbol: Optional[str] = None
    ) -> int:
        """Count strategies with optional filters"""

        stmt = select(func.count(StrategyModel.id))

        # Apply filters
        conditions = []
        if status:
            conditions.append(StrategyModel.status == status.value)  # type: ignore
        if symbol:
            conditions.append(StrategyModel.symbol == symbol)  # type: ignore

        if conditions:
            stmt = stmt.where(and_(*conditions))  # type: ignore

        result = await self.session.execute(stmt)
        count = result.scalar()
        return count or 0

    async def get_active_strategies(self) -> List[Strategy]:
        """Get all active strategies"""

        stmt = (
            select(StrategyModel)
            .options(selectinload(StrategyModel.grid_orders))
            .where(StrategyModel.status == StrategyStatus.ACTIVE.value)  # type: ignore
            .order_by(StrategyModel.created_at.desc())
        )

        result = await self.session.execute(stmt)
        models = result.scalars().all()

        return [self.mapper.model_to_entity(model) for model in models]
