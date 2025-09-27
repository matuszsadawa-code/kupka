"""
API endpoints for managing trading strategies
"""
from typing import Any, Dict, List, Optional
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import APIRouter, Depends, HTTPException

from ....core.models.strategy import Strategy
from ....core.models.grid_order import GridOrder
from ....core.models.strategy_dto import StrategyResponse, StrategyUpdate
from ....core.enums import StrategyStatus
from ....infrastructure.database import get_db

router = APIRouter(prefix="/strategies", tags=["strategies"])

@router.get("/{strategy_id}", response_model=StrategyResponse)
async def get_strategy(strategy_id: int, db: AsyncSession = Depends(get_db)) -> StrategyResponse:
    """
    Get strategy details

    Returns detailed information about a specific strategy.
    """
    try:
        # Get base strategy info
        query = select(Strategy).where(Strategy.id == strategy_id)
        result = await db.execute(query)
        strategy = result.scalar_one_or_none()

        if not strategy:
            raise HTTPException(status_code=404, detail="Strategy not found")

        response = StrategyResponse.model_validate(strategy)
        
        # Get grid levels stats
        stats_query = (
            select(
                func.count(GridOrder.id).label('levels_count'),
                func.avg(GridOrder.allocated_usdt).label('avg_capital')
            )
            .where(GridOrder.strategy_id == strategy_id)
        )
        result = await db.execute(stats_query)
        stats = result.one()
        
        # Update response with calculated values
        response.levels_count = stats.levels_count
        avg_capital = stats.avg_capital
        response.capital_per_level = float(avg_capital) if avg_capital else 0.0
        
        # Calculate ROI percentage
        if strategy.pnl_total and strategy.capital_usdt:
            roi = (strategy.pnl_total / strategy.capital_usdt) * 100
            response.roi_pct = roi
        else:
            response.roi_pct = 0.0

        return response

    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to get strategy", 
                    strategy_id=strategy_id, 
                    error=str(e))
        raise HTTPException(
            status_code=500,
            detail="Internal server error"
        )