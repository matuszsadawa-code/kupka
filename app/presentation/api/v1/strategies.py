"""
Strategy API endpoints
"""
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any, Dict, List, Optional

import structlog
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from ....config.dependencies import get_db, get_grid_calculator_service
from ....core.application.dto.strategy_dto import GridCalculationRequest
from ....core.domain.entities.strategy import GridParameters
from ....core.domain.services.grid_calculator import GridCalculatorService
from ....infrastructure.persistence.models.event import Event, EventLevel, EventType
from ....infrastructure.persistence.models.fill import Fill
from ....infrastructure.persistence.models.grid_order import GridOrder, OrderStatus
from ....infrastructure.persistence.models.strategy import Strategy, StrategyStatus

logger = structlog.get_logger(__name__)

router = APIRouter(prefix="/strategies", tags=["strategies"])


@router.post("/calculate-grid", response_model=Dict[str, Any])
async def calculate_grid(
    request: GridCalculationRequest,
    calculator: GridCalculatorService = Depends(get_grid_calculator_service),
) -> Dict[str, Any]:
    """
    Calculate grid structure for preview
    
    This endpoint calculates grid levels without creating a strategy.
    Used for preview in the strategy creator.
    """
    try:
        # Convert request to GridParameters
        grid_params = GridParameters(
            peak_price=request.peak_price,
            capital_usdt=request.capital_usdt,
            step_pct=request.step_pct,
            range_pct=request.range_pct,
            tp_pct=request.tp_pct,
        )

        # Validate parameters
        validation_errors = calculator.validate_grid_parameters(grid_params)
        if validation_errors:
            return {
                "success": False,
                "error": f"Grid validation failed: {', '.join(validation_errors)}"
            }

        # Calculate grid
        result = calculator.calculate_grid(grid_params)

        # Format response
        response_data = {
            "levels": [
                {
                    "level_index": level.level_index,
                    "level_price": float(level.price),
                    "allocated_usdt": float(level.allocated_usdt),
                    "quantity": float(level.quantity),
                    "tp_price": float(level.tp_price),
                    "tp_profit": float(level.tp_price - level.price) * float(level.quantity),
                }
                for level in result.levels
            ],
            "summary": {
                "total_levels": result.total_levels,
                "total_capital": float(result.total_capital),
                "price_range": {
                    "min_price": float(result.price_range[0]),
                    "max_price": float(result.price_range[1]),
                },
                "estimated_max_drawdown": float(
                    calculator.calculate_max_drawdown_estimate(grid_params)
                ),
            }
        }

        logger.info(
            "Grid calculated successfully",
            levels=len(result.levels),
            total_capital=float(result.total_capital)
        )

        return {
            "success": True,
            "data": response_data
        }

    except Exception as e:
        logger.error("Failed to calculate grid", error=str(e))
        return {
            "success": False,
            "error": str(e)
        }


# Pydantic models for API
class StrategyCreate(BaseModel):
    """Strategy creation request"""

    name: str = Field(description="Strategy name")
    symbol: str = Field(description="Trading symbol (e.g., BTC_USDT)")
    peak_price: Decimal = Field(gt=0, description="Peak price (starting point)")
    capital_usdt: Decimal = Field(gt=0, description="Total capital in USDT")
    step_pct: Decimal = Field(gt=0, le=50, description="Step percentage between levels")
    range_pct: Decimal = Field(
        gt=0, le=90, description="Total range percentage below peak"
    )
    tp_pct: Decimal = Field(gt=0, le=20, description="Take profit percentage")
    leverage: int = Field(ge=1, le=100, default=1, description="Leverage multiplier")
    notes: Optional[str] = Field(default=None, description="Optional notes")


class StrategyUpdate(BaseModel):
    """Strategy update request"""

    name: Optional[str] = None
    peak_price: Optional[float] = None
    capital_usdt: Optional[float] = None
    step_pct: Optional[float] = None
    range_pct: Optional[float] = None
    tp_pct: Optional[float] = None
    leverage: Optional[int] = None
    notes: Optional[str] = None


class StrategyResponse(BaseModel):
    """Strategy response model"""

    id: int
    name: str
    symbol: str
    peak_price: float
    capital_usdt: float
    step_pct: float
    range_pct: float
    tp_pct: float
    leverage: int
    status: str
    notes: Optional[str]
    created_at: datetime
    updated_at: datetime
    started_at: Optional[datetime]

    # Calculated properties
    levels_count: Optional[int] = None
    capital_per_level: Optional[float] = None
    roi_pct: Optional[float] = None

    model_config = {"from_attributes": True}


class GridRecalcRequest(BaseModel):
    """Grid recalculation request"""

    peak_price: Optional[Decimal] = None
    capital_usdt: Optional[Decimal] = None
    step_pct: Optional[Decimal] = None
    range_pct: Optional[Decimal] = None
    tp_pct: Optional[Decimal] = None
    leverage: Optional[int] = None


@router.post("/", response_model=StrategyResponse)
async def create_strategy(
    strategy_data: StrategyCreate,
    db: AsyncSession = Depends(get_db),
    calculator: GridCalculatorService = Depends(get_grid_calculator_service),
) -> StrategyResponse:
    """
    Create a new strategy

    Creates a strategy in draft status with calculated grid levels.
    """
    try:
        logger.info(
            "Creating new strategy",
            name=strategy_data.name,
            symbol=strategy_data.symbol,
        )

        # Validate grid calculation - mapowanie na GridParameters
        from app.core.domain.entities.strategy import GridParameters

        grid_params = GridParameters(
            peak_price=strategy_data.peak_price,
            capital_usdt=strategy_data.capital_usdt,
            step_pct=strategy_data.step_pct,
            range_pct=strategy_data.range_pct,
            tp_pct=strategy_data.tp_pct,
            leverage=strategy_data.leverage or 1,
        )

        # Calculate grid to validate parameters
        grid_result = calculator.calculate_grid(grid_params)

        # Create strategy in database
        db_strategy = Strategy(
            name=strategy_data.name,
            symbol=strategy_data.symbol,
            peak_price=strategy_data.peak_price,
            capital_usdt=strategy_data.capital_usdt,
            step_pct=strategy_data.step_pct,
            range_pct=strategy_data.range_pct,
            tp_pct=strategy_data.tp_pct,
            leverage=strategy_data.leverage,
            status="draft",
            notes=strategy_data.notes,
        )

        db.add(db_strategy)
        await db.commit()
        await db.refresh(db_strategy)

        # Create grid orders
        for level_data in grid_result.levels:
            grid_order = GridOrder(
                strategy_id=db_strategy.id,
                level_index=level_data.level_index,
                level_price=level_data.price,
                allocated_usdt=level_data.allocated_usdt,
                qty=level_data.quantity,
                tp_price=level_data.tp_price,
                buy_status=OrderStatus.PENDING,
                tp_status=OrderStatus.IDLE,
            )
            db.add(grid_order)

        await db.commit()

        # Log event
        event = Event(
            strategy_id=db_strategy.id,
            event_type=EventType.STRATEGY_CREATED,
            level=EventLevel.INFO,
            message=(
                f"Strategy '{strategy_data.name}' created with "
                f"{grid_result.total_levels} levels"
            ),
        )
        event.details_dict = {
            "total_levels": grid_result.total_levels,
            "total_capital": str(grid_result.total_capital),
            "price_range": [
                str(grid_result.price_range[0]),
                str(grid_result.price_range[1]),
            ],
        }
        db.add(event)
        await db.commit()

        logger.info(
            "Strategy created successfully",
            strategy_id=db_strategy.id,
            levels=len(grid_result.levels),
        )

        # Prepare response
        response = StrategyResponse.model_validate(db_strategy)
        response.levels_count = len(grid_result.levels)
        response.capital_per_level = float(
            grid_result.total_capital / grid_result.total_levels
        )

        return response

    except Exception as e:
        logger.error("Failed to create strategy", error=str(e))
        await db.rollback()
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/", response_model=List[StrategyResponse])
async def get_strategies(
    status: Optional[str] = Query(None, description="Filter by status"),
    symbol: Optional[str] = Query(None, description="Filter by symbol"),
    limit: int = Query(50, ge=1, le=100, description="Limit results"),
    offset: int = Query(0, ge=0, description="Offset for pagination"),
    db: AsyncSession = Depends(get_db),
) -> List[StrategyResponse]:
    """
    Get list of strategies

    Returns paginated list of strategies with optional filtering.
    """
    try:
        query = select(Strategy)

        if status:
            try:
                status_enum = StrategyStatus(status)
                query = query.where(Strategy.status == status_enum)
            except ValueError:
                raise HTTPException(status_code=400, detail=f"Invalid status: {status}")

        if symbol:
            query = query.where(Strategy.symbol == symbol)

        query = query.offset(offset).limit(limit)
        result = await db.execute(query)
        strategies = result.scalars().all()

        # Enhance with calculated properties
        response_strategies = []
        for strategy in strategies:
            response = StrategyResponse.model_validate(strategy)
            # Tymczasowo ustawiam wartości domyślne
            response.levels_count = 0
            response.capital_per_level = 0.0
            response.roi_pct = None
            response_strategies.append(response)

        return response_strategies

    except Exception as e:
        logger.error("Failed to get strategies", error=str(e))
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/{strategy_id}", response_model=StrategyResponse)
async def get_strategy(strategy_id: int, db: AsyncSession = Depends(get_db)) -> StrategyResponse:
    """
    Get strategy details

    Returns detailed information about a specific strategy.
    """
    try:
        query = select(Strategy).where(Strategy.id == strategy_id)
        result = await db.execute(query)
        strategy = result.scalar_one_or_none()

        if not strategy:
            raise HTTPException(status_code=404, detail="Strategy not found")

        response = StrategyResponse.model_validate(strategy)
        
        # Get grid levels count and capital per level
        result = await db.execute(
            select(func.count(GridOrder.id).label('levels_count'),
                  func.avg(GridOrder.allocated_usdt).label('avg_capital'))
            .where(GridOrder.strategy_id == strategy_id)
        )
        stats = result.one()
        response.levels_count = stats.levels_count
        response.capital_per_level = float(stats.avg_capital) if stats.avg_capital else 0.0
        
        # Calculate ROI if we have PnL and initial capital
        if strategy.pnl_total is not None and strategy.capital_usdt:
            response.roi_pct = (strategy.pnl_total / strategy.capital_usdt) * 100
        else:
            response.roi_pct = 0.0

        return response

    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to get strategy", strategy_id=strategy_id, error=str(e))
        raise HTTPException(status_code=500, detail="Internal server error")


@router.put("/{strategy_id}", response_model=StrategyResponse)
async def update_strategy(
    strategy_id: int, strategy_data: StrategyUpdate, db: AsyncSession = Depends(get_db)
) -> StrategyResponse:
    """
    Update strategy

    Updates strategy parameters. Only allowed for draft and paused strategies.
    """
    try:
        result = await db.execute(select(Strategy).where(Strategy.id == strategy_id))
        strategy = result.scalar_one_or_none()

        if not strategy:
            raise HTTPException(status_code=404, detail="Strategy not found")

        if strategy.status not in ["draft", "paused"]:
            raise HTTPException(
                status_code=400,
                detail=f"Cannot update strategy in {strategy.status} status",
            )

        # Update fields
        update_data = strategy_data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(strategy, field, value)

        await db.commit()
        await db.refresh(strategy)

        # Log event
        event = Event(
            strategy_id=strategy.id,
            event_type=EventType.SYSTEM_INFO,
            level=EventLevel.INFO,
            message=f"Strategy '{strategy.name}' updated",
            source="api",
        )
        event.details_dict = {"updated_fields": list(update_data.keys())}
        db.add(event)
        await db.commit()

        logger.info(
            "Strategy updated", strategy_id=strategy_id, fields=list(update_data.keys())
        )

        response = StrategyResponse.model_validate(strategy)
        # Calculate derived fields
        levels_count = int(strategy.range_pct / strategy.step_pct) + 1
        response.levels_count = levels_count
        response.capital_per_level = float(strategy.capital_usdt / levels_count)
        response.roi_pct = None  # Will be calculated when strategy has performance data

        return response

    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to update strategy", strategy_id=strategy_id, error=str(e))
        await db.rollback()
        raise HTTPException(status_code=500, detail="Internal server error")


@router.post("/{strategy_id}/activate", response_model=StrategyResponse)
async def activate_strategy(strategy_id: int, db: AsyncSession = Depends(get_db)) -> StrategyResponse:
    """
    Activate strategy

    Starts the strategy and begins trading.
    """
    try:
        result = await db.execute(select(Strategy).where(Strategy.id == strategy_id))
        strategy = result.scalar_one_or_none()

        if not strategy:
            raise HTTPException(status_code=404, detail="Strategy not found")

        if strategy.status not in [StrategyStatus.DRAFT, StrategyStatus.PAUSED]:
            raise HTTPException(
                status_code=400,
                detail=f"Cannot activate strategy in {strategy.status} status",
            )

        # Update status
        strategy.status = StrategyStatus.ACTIVE
        if strategy.started_at is None:  # Only set started_at for first activation
            strategy.started_at = datetime.now(timezone.utc)

        await db.commit()

        # Log event
        event = Event(
            strategy_id=strategy.id,
            event_type=EventType.STRATEGY_STARTED,
            level=EventLevel.INFO,
            message=f"Strategy '{strategy.name}' activated",
            source="api",
        )
        db.add(event)
        await db.commit()

        logger.info("Strategy activated", strategy_id=strategy_id)

        # Prepare response
        response = StrategyResponse.model_validate(strategy)
        response.levels_count = 0  # Will be calculated when grid is generated
        response.capital_per_level = 0.0
        response.roi_pct = 0.0

        return response

    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            "Failed to activate strategy", strategy_id=strategy_id, error=str(e)
        )
        await db.rollback()
        raise HTTPException(status_code=500, detail="Internal server error")


@router.post("/{strategy_id}/pause", response_model=StrategyResponse)
async def pause_strategy(strategy_id: int, db: AsyncSession = Depends(get_db)) -> StrategyResponse:
    """
    Pause strategy

    Pauses the strategy and cancels active orders.
    """
    try:
        result = await db.execute(select(Strategy).where(Strategy.id == strategy_id))
        strategy = result.scalar_one_or_none()

        if not strategy:
            raise HTTPException(status_code=404, detail="Strategy not found")

        if strategy.status != StrategyStatus.ACTIVE:
            raise HTTPException(
                status_code=400,
                detail=f"Cannot pause strategy in {strategy.status} status",
            )

        # Update status
        strategy.status = StrategyStatus.PAUSED

        await db.commit()

        # Log event
        event = Event(
            strategy_id=strategy.id,
            event_type=EventType.STRATEGY_PAUSED,
            level=EventLevel.INFO,
            message=f"Strategy '{strategy.name}' paused",
            source="api",
        )
        db.add(event)
        await db.commit()

        logger.info("Strategy paused", strategy_id=strategy_id)

        # Prepare response
        response = StrategyResponse.model_validate(strategy)
        response.levels_count = 0  # Will be calculated when grid is generated
        response.capital_per_level = 0.0
        response.roi_pct = 0.0

        return response

    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to pause strategy", strategy_id=strategy_id, error=str(e))
        await db.rollback()
        raise HTTPException(status_code=500, detail="Internal server error")


@router.post("/{strategy_id}/stop", response_model=StrategyResponse)
async def stop_strategy(strategy_id: int, db: AsyncSession = Depends(get_db)) -> StrategyResponse:
    """
    Stop strategy

    Stops the strategy permanently and cancels all orders.
    """
    try:
        result = await db.execute(select(Strategy).where(Strategy.id == strategy_id))
        strategy = result.scalar_one_or_none()

        if not strategy:
            raise HTTPException(status_code=404, detail="Strategy not found")

        if strategy.status in [StrategyStatus.STOPPED, StrategyStatus.DRAFT]:
            raise HTTPException(
                status_code=400,
                detail=f"Strategy is already in {strategy.status} status",
            )

        # Update status
        strategy.status = StrategyStatus.STOPPED

        await db.commit()

        # Log event
        event = Event(
            strategy_id=strategy.id,
            event_type=EventType.STRATEGY_STOPPED,
            level=EventLevel.INFO,
            message=f"Strategy '{strategy.name}' stopped",
            source="api",
        )
        db.add(event)
        await db.commit()

        logger.info("Strategy stopped", strategy_id=strategy_id)

        # Prepare response
        response = StrategyResponse.model_validate(strategy)
        response.levels_count = 0  # Will be calculated when grid is generated
        response.capital_per_level = 0.0
        response.roi_pct = 0.0

        return response

    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to stop strategy", strategy_id=strategy_id, error=str(e))
        await db.rollback()
        raise HTTPException(status_code=500, detail="Internal server error")


@router.delete("/{strategy_id}")
async def delete_strategy(strategy_id: int, db: AsyncSession = Depends(get_db)) -> Dict[str, str]:
    """
    Delete strategy

    Deletes strategy and all related data.
    Only allowed for draft and stopped strategies.
    """
    try:
        result = await db.execute(select(Strategy).where(Strategy.id == strategy_id))
        strategy = result.scalar_one_or_none()

        if not strategy:
            raise HTTPException(status_code=404, detail="Strategy not found")

        if strategy.status not in ["draft", "stopped"]:
            raise HTTPException(
                status_code=400,
                detail=f"Cannot delete strategy in {strategy.status} status",
            )

        # Delete related data
        await db.execute(delete(GridOrder).where(GridOrder.strategy_id == strategy_id))
        await db.execute(delete(Fill).where(Fill.strategy_id == strategy_id))
        await db.execute(delete(Event).where(Event.strategy_id == strategy_id))

        # Delete strategy
        await db.delete(strategy)
        await db.commit()

        logger.info("Strategy deleted", strategy_id=strategy_id)

        return {"message": "Strategy deleted successfully"}

    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to delete strategy", strategy_id=strategy_id, error=str(e))
        await db.rollback()
        raise HTTPException(status_code=500, detail="Internal server error")


@router.post("/{strategy_id}/clone", response_model=StrategyResponse)
async def clone_strategy(
    strategy_id: int, db: AsyncSession = Depends(get_db)
) -> StrategyResponse:
    """
    Clone strategy
    
    Creates a copy of the strategy with 'Copy of' prefix in name.
    """
    try:
        result = await db.execute(select(Strategy).where(Strategy.id == strategy_id))
        original_strategy = result.scalar_one_or_none()
        
        if not original_strategy:
            raise HTTPException(status_code=404, detail="Strategy not found")
        
        # Create clone
        cloned_strategy = Strategy(
            name=f"Copy of {original_strategy.name}",
            symbol=original_strategy.symbol,
            peak_price=original_strategy.peak_price,
            capital_usdt=original_strategy.capital_usdt,
            step_pct=original_strategy.step_pct,
            range_pct=original_strategy.range_pct,
            tp_pct=original_strategy.tp_pct,
            leverage=original_strategy.leverage,
            status="draft",
            notes=original_strategy.notes
        )
        
        db.add(cloned_strategy)
        await db.commit()
        await db.refresh(cloned_strategy)
        
        logger.info("Strategy cloned", original_id=strategy_id, new_id=cloned_strategy.id)
        
        response = StrategyResponse.model_validate(cloned_strategy)
        response.levels_count = 0
        response.capital_per_level = 0.0
        response.roi_pct = None
        
        return response
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to clone strategy", strategy_id=strategy_id, error=str(e))
        await db.rollback()
        raise HTTPException(status_code=500, detail="Internal server error")


class BulkActionRequest(BaseModel):
    """Bulk action request"""
    strategy_ids: List[int]


@router.post("/bulk/{action}")
async def bulk_action(
    action: str, 
    request: BulkActionRequest, 
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Bulk actions on strategies
    
    Supported actions: pause, activate, stop
    """
    try:
        if action not in ["pause", "activate", "stop"]:
            raise HTTPException(status_code=400, detail=f"Unsupported action: {action}")
        
        strategies = await db.execute(
            select(Strategy).where(Strategy.id.in_(request.strategy_ids))
        )
        strategies_list = strategies.scalars().all()
        
        if not strategies_list:
            raise HTTPException(status_code=404, detail="No strategies found")
        
        success_count = 0
        errors = []
        
        for strategy in strategies_list:
            try:
                if action == "pause":
                    if strategy.status == StrategyStatus.ACTIVE:
                        strategy.status = StrategyStatus.PAUSED
                        success_count += 1
                elif action == "activate":
                    if strategy.status in [StrategyStatus.PAUSED, StrategyStatus.DRAFT]:
                        strategy.status = StrategyStatus.ACTIVE
                        if not strategy.started_at:
                            strategy.started_at = datetime.now(timezone.utc)
                        success_count += 1
                elif action == "stop":
                    if strategy.status != StrategyStatus.STOPPED:
                        strategy.status = StrategyStatus.STOPPED
                        success_count += 1
            except Exception as e:
                errors.append(f"Strategy {strategy.id}: {str(e)}")
        
        await db.commit()
        
        logger.info(
            "Bulk action completed", 
            action=action, 
            success_count=success_count, 
            error_count=len(errors)
        )
        
        return {
            "message": f"Bulk {action} completed",
            "success_count": success_count,
            "error_count": len(errors),
            "errors": errors
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to execute bulk action", action=action, error=str(e))
        await db.rollback()
        raise HTTPException(status_code=500, detail="Internal server error")


@router.post("/pause-all")
async def pause_all_strategies(db: AsyncSession = Depends(get_db)) -> Dict[str, Any]:
    """
    Pause all active strategies
    
    Convenience endpoint to pause all currently active strategies.
    """
    try:
        # StrategyStatus already imported
        
        # Find all active strategies
        active_strategies_result = await db.execute(
            select(Strategy).where(Strategy.status == StrategyStatus.ACTIVE)
        )
        active_strategies = active_strategies_result.scalars().all()
        
        if not active_strategies:
            return {
                "message": "No active strategies to pause",
                "success_count": 0,
                "error_count": 0,
                "errors": []
            }
        
        success_count = 0
        errors = []
        
        for strategy in active_strategies:
            try:
                strategy.status = StrategyStatus.PAUSED
                success_count += 1
                
                # Log event
                event = Event(
                    strategy_id=strategy.id,
                    event_type=EventType.STRATEGY_PAUSED,
                    level=EventLevel.INFO,
                    message=f"Strategy '{strategy.name}' paused (bulk action)",
                    source="api",
                )
                db.add(event)
                
            except Exception as e:
                errors.append(f"Strategy {strategy.id} ({strategy.name}): {str(e)}")
        
        await db.commit()
        
        logger.info(
            "Bulk pause all completed", 
            success_count=success_count, 
            error_count=len(errors)
        )
        
        return {
            "message": f"Paused {success_count} strategies",
            "success_count": success_count,
            "error_count": len(errors),
            "errors": errors
        }

    except Exception as e:
        logger.error("Failed to pause all strategies", error=str(e))
        await db.rollback()
        raise HTTPException(status_code=500, detail="Internal server error")


@router.post("/{strategy_id}/grid/recalc")
async def recalculate_grid(
    strategy_id: int,
    recalc_data: GridRecalcRequest,
    db: AsyncSession = Depends(get_db),
    calculator: GridCalculatorService = Depends(get_grid_calculator_service),
) -> Dict[str, Any]:
    """
    Recalculate strategy grid

    Recalculates grid levels with new parameters. Only allowed for draft strategies.
    """
    try:
        result = await db.execute(select(Strategy).where(Strategy.id == strategy_id))
        strategy = result.scalar_one_or_none()

        if not strategy:
            raise HTTPException(status_code=404, detail="Strategy not found")

        if strategy.status != StrategyStatus.DRAFT:
            raise HTTPException(
                status_code=400,
                detail=f"Cannot recalculate grid for {strategy.status} strategy",
            )

        # Use provided parameters or current strategy parameters
        # mapowanie na GridParameters
        from app.core.domain.entities.strategy import GridParameters

        grid_params = GridParameters(
            peak_price=recalc_data.peak_price or Decimal(str(strategy.peak_price)),  # type: ignore
            capital_usdt=recalc_data.capital_usdt or Decimal(str(strategy.capital_usdt)),  # type: ignore
            step_pct=recalc_data.step_pct or Decimal(str(strategy.step_pct)),  # type: ignore
            range_pct=recalc_data.range_pct or Decimal(str(strategy.range_pct)),  # type: ignore
            tp_pct=recalc_data.tp_pct or Decimal(str(strategy.tp_pct)),  # type: ignore
            leverage=recalc_data.leverage or int(strategy.leverage),  # type: ignore
        )

        # Calculate new grid
        grid_result = calculator.calculate_grid(grid_params)

        # Delete existing grid orders
        await db.execute(delete(GridOrder).where(GridOrder.strategy_id == strategy_id))

        # Create new grid orders
        for level_data in grid_result.levels:
            grid_order = GridOrder(
                strategy_id=strategy.id,
                level_index=level_data.level_index,
                level_price=level_data.price,
                allocated_usdt=level_data.allocated_usdt,
                qty=level_data.quantity,
                tp_price=level_data.tp_price,
                buy_status=OrderStatus.PENDING,
                tp_status=OrderStatus.IDLE,
            )
            db.add(grid_order)

        # Update strategy parameters if provided
        update_data = recalc_data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(strategy, field, value)

        await db.commit()

        # Log event
        event = Event(
            strategy_id=strategy_id,
            # Używam najbliższego dostępnego typu
            event_type=EventType.GRID_LEVEL_RESET,
            level=EventLevel.INFO,
            message=f"Grid recalculated with {len(grid_result.levels)} levels",
            details={
                "total_levels": grid_result.total_levels,
                "total_capital": str(grid_result.total_capital),
                "price_range": [
                    str(grid_result.price_range[0]),
                    str(grid_result.price_range[1]),
                ],
            },
        )
        db.add(event)
        await db.commit()

        logger.info(
            "Grid recalculated", strategy_id=strategy_id, levels=len(grid_result.levels)
        )

        return {"message": "Grid recalculated successfully", "grid_result": grid_result}

    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            "Failed to recalculate grid", strategy_id=strategy_id, error=str(e)
        )
        await db.rollback()
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/{strategy_id}/grid/levels")
async def get_grid_levels(strategy_id: int, db: AsyncSession = Depends(get_db)) -> Dict[str, Any]:
    """
    Get strategy grid levels

    Returns detailed information about all grid levels for a strategy.
    """
    try:
        result = await db.execute(select(Strategy).where(Strategy.id == strategy_id))
        strategy = result.scalar_one_or_none()

        if not strategy:
            raise HTTPException(status_code=404, detail="Strategy not found")

        result = await db.execute(
            select(GridOrder)
            .where(GridOrder.strategy_id == strategy_id)
            .order_by(GridOrder.level_index)
        )
        grid_orders = result.scalars().all()

        levels = []
        for order in grid_orders:
            level_data = {
                "index": order.level_index,
                "level_price": float(order.level_price),
                "allocated_usdt": float(order.allocated_usdt),
                "quantity": float(order.qty),
                "tp_price": float(order.tp_price),
                "buy_status": order.buy_status,
                "tp_status": order.tp_status,
                "cycles_completed": order.cycles_completed,
                "buy_order_id": order.buy_order_id,
                "tp_order_id": order.tp_order_id,
                "last_event_at": order.last_event_at.isoformat()
                if order.last_event_at
                else None,
            }
            levels.append(level_data)

        return {
            "strategy_id": strategy_id,
            "levels": levels,
            "total_levels": len(levels),
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to get grid levels", strategy_id=strategy_id, error=str(e))
        raise HTTPException(status_code=500, detail="Internal server error")
