"""
Statistics API endpoints
"""
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

import structlog
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import and_, func, select, case
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from ....config.dependencies import get_db
from ....core.application.services.balance_service import BalanceService
from ....infrastructure.persistence.models.event import Event
from ....infrastructure.persistence.models.fill import Fill
from ....infrastructure.persistence.models.grid_order import GridOrder, OrderStatus
from ....infrastructure.persistence.models.stats import StatsDaily, StatsStrategy
from ....infrastructure.persistence.models.strategy import Strategy

logger = structlog.get_logger(__name__)

router = APIRouter(prefix="/stats", tags=["statistics"])


class BalanceInfo(BaseModel):
    """Balance information for overview"""
    
    current: float
    change_7d: Optional[float] = None
    change_30d: Optional[float] = None


class OverviewStats(BaseModel):
    """Overview statistics response"""

    total_strategies: int
    active_strategies: int
    paused_strategies: int
    stopped_strategies: int
    draft_strategies: int

    total_capital_usdt: float
    active_capital_usdt: float

    active_buy_orders: int
    active_tp_orders: int

    pnl_24h: float
    pnl_7d: float
    pnl_30d: float
    pnl_total: float

    total_fills: int
    fills_24h: int

    top_strategy_name: Optional[str] = None
    top_strategy_pnl: Optional[float] = None
    
    # Balance information
    balance: BalanceInfo


class StrategyStats(BaseModel):
    """Strategy statistics response"""

    strategy_id: int
    strategy_name: str
    symbol: str
    status: str

    # Grid info
    levels_count: int
    capital_usdt: float
    capital_per_level: float

    # Performance
    pnl_total: float
    pnl_24h: float
    pnl_7d: float
    roi_pct: float

    # Activity
    total_fills: int
    buy_fills: int
    sell_fills: int
    cycles_completed: int

    # Orders
    active_buy_orders: int
    active_tp_orders: int

    # Timing
    created_at: str
    started_at: Optional[str]
    last_activity: Optional[str]


class EventResponse(BaseModel):
    """Event response model"""

    id: int
    strategy_id: Optional[int]
    strategy_name: Optional[str]
    symbol: Optional[str]
    event_type: str
    level: str
    message: str
    details: Optional[dict]
    icon_type: str  # success, info, warning, error
    display_title: str
    display_details: str
    timestamp: Optional[str]
    relative_time: Optional[str]

    class Config:
        from_attributes = True


@router.get("/overview", response_model=OverviewStats)
async def get_overview_stats(db: AsyncSession = Depends(get_db)) -> OverviewStats:
    """Get overview statistics"""
    try:
        from ....infrastructure.persistence.models.strategy import StrategyStatus

        # Strategy counts by status
        strategy_counts_query = select(
            func.count(Strategy.id).label("total"),
            func.sum(case((Strategy.status == StrategyStatus.ACTIVE, 1), else_=0)).label("active"),
            func.sum(case((Strategy.status == StrategyStatus.PAUSED, 1), else_=0)).label("paused"),
            func.sum(case((Strategy.status == StrategyStatus.STOPPED, 1), else_=0)).label("stopped"),
            func.sum(case((Strategy.status == StrategyStatus.DRAFT, 1), else_=0)).label("draft"),
            func.sum(Strategy.capital_usdt).label("total_capital"),
            func.sum(case((Strategy.status == StrategyStatus.ACTIVE, Strategy.capital_usdt), else_=0)).label("active_capital"),
        )

        strategy_result = await db.execute(strategy_counts_query)
        strategy_stats = strategy_result.fetchone()

        total_strategies = int(strategy_stats.total or 0)
        active_strategies = int(strategy_stats.active or 0)
        paused_strategies = int(strategy_stats.paused or 0)
        stopped_strategies = int(strategy_stats.stopped or 0)
        draft_strategies = int(strategy_stats.draft or 0)
        total_capital_usdt = float(strategy_stats.total_capital or 0.0)
        active_capital_usdt = float(strategy_stats.active_capital or 0.0)

        # Active orders counts
        active_buy_orders_result = await db.execute(
            select(func.count(GridOrder.id)).where(
                and_(
                    GridOrder.buy_status == OrderStatus.PENDING,
                    GridOrder.strategy_id.in_(
                        select(Strategy.id).where(Strategy.status == StrategyStatus.ACTIVE)
                    ),
                )
            )
        )
        active_buy_orders = active_buy_orders_result.scalar() or 0

        active_tp_orders_result = await db.execute(
            select(func.count(GridOrder.id)).where(
                and_(
                    GridOrder.tp_status == OrderStatus.PENDING,
                    GridOrder.strategy_id.in_(
                        select(Strategy.id).where(Strategy.status == StrategyStatus.ACTIVE)
                    ),
                )
            )
        )
        active_tp_orders = active_tp_orders_result.scalar() or 0

        # PnL calculations from aggregated stats
        end_date = datetime.utcnow().date()
        day_ago = end_date - timedelta(days=1)
        week_ago = end_date - timedelta(days=7)
        month_ago = end_date - timedelta(days=30)

        pnl_24h_result = await db.execute(
            select(func.sum(StatsDaily.realized_pnl)).where(StatsDaily.date >= day_ago)
        )
        pnl_24h = float(pnl_24h_result.scalar() or 0.0)

        pnl_7d_result = await db.execute(
            select(func.sum(StatsDaily.realized_pnl)).where(StatsDaily.date >= week_ago)
        )
        pnl_7d = float(pnl_7d_result.scalar() or 0.0)

        pnl_30d_result = await db.execute(
            select(func.sum(StatsDaily.realized_pnl)).where(StatsDaily.date >= month_ago)
        )
        pnl_30d = float(pnl_30d_result.scalar() or 0.0)

        # Total PnL from lifetime stats
        pnl_total_result = await db.execute(
            select(func.sum(StatsStrategy.total_realized_pnl))
        )
        pnl_total = float(pnl_total_result.scalar() or 0.0)

        # Total fills (orders) from aggregated daily stats
        total_counts_result = await db.execute(
            select(
                func.sum(StatsDaily.total_buy_orders).label("buys"),
                func.sum(StatsDaily.total_sell_orders).label("sells"),
            )
        )
        total_counts = total_counts_result.fetchone()
        total_fills = int((total_counts.buys or 0) + (total_counts.sells or 0))

        fills_24h_result = await db.execute(
            select(
                func.sum(StatsDaily.total_buy_orders).label("buys"),
                func.sum(StatsDaily.total_sell_orders).label("sells"),
            ).where(StatsDaily.date >= day_ago)
        )
        fills_24h_counts = fills_24h_result.fetchone()
        fills_24h = int((fills_24h_counts.buys or 0) + (fills_24h_counts.sells or 0))

        # Top strategy by total realized PnL
        top_strategy_result = await db.execute(
            select(
                Strategy.name,
                StatsStrategy.total_realized_pnl.label("total_pnl"),
            )
            .select_from(Strategy)
            .join(StatsStrategy, Strategy.id == StatsStrategy.strategy_id, isouter=True)
            .order_by(func.coalesce(StatsStrategy.total_realized_pnl, 0).desc())
            .limit(1)
        )
        top_strategy = top_strategy_result.fetchone()
        top_strategy_name = top_strategy.name if top_strategy else None
        top_strategy_pnl = (
            float(top_strategy.total_pnl)
            if top_strategy and top_strategy.total_pnl is not None
            else None
        )

        return OverviewStats(
            total_strategies=total_strategies,
            active_strategies=active_strategies,
            paused_strategies=paused_strategies,
            stopped_strategies=stopped_strategies,
            draft_strategies=draft_strategies,
            total_capital_usdt=total_capital_usdt,
            active_capital_usdt=active_capital_usdt,
            active_buy_orders=active_buy_orders,
            active_tp_orders=active_tp_orders,
            pnl_24h=pnl_24h,
            pnl_7d=pnl_7d,
            pnl_30d=pnl_30d,
            pnl_total=pnl_total,
            total_fills=total_fills,
            fills_24h=fills_24h,
            top_strategy_name=top_strategy_name,
            top_strategy_pnl=top_strategy_pnl,
        )

    except Exception as e:
        logger.error("Failed to get overview stats", error=str(e))
        raise HTTPException(
            status_code=500, detail=f"Failed to retrieve overview stats: {str(e)}"
        )


@router.get("/strategy/{strategy_id}", response_model=StrategyStats)
async def get_strategy_stats(
    strategy_id: int, db: AsyncSession = Depends(get_db)
) -> StrategyStats:
    """Get detailed statistics for a specific strategy"""
    try:
        result = await db.execute(select(Strategy).where(Strategy.id == strategy_id))
        strategy = result.scalar_one_or_none()

        if not strategy:
            raise HTTPException(status_code=404, detail="Strategy not found")

        # Grid info
        levels_count_result = await db.execute(
            select(func.count(GridOrder.id)).where(GridOrder.strategy_id == strategy_id)
        )
        levels_count = levels_count_result.scalar() or 0

        # Fill counts
        fill_counts_result = await db.execute(
            select(func.count(Fill.id).label("count"), Fill.side)
            .where(Fill.strategy_id == strategy_id)
            .group_by(Fill.side)
        )
        fill_counts = fill_counts_result.fetchall()

        fill_counts_dict = {side: count for side, count in fill_counts}
        total_fills = sum(fill_counts_dict.values())

        # Cycles completed
        cycles_result = await db.execute(
            select(func.sum(GridOrder.cycles_completed)).where(
                GridOrder.strategy_id == strategy_id
            )
        )
        cycles_completed = cycles_result.scalar() or 0

        # Active orders
        active_buy_result = await db.execute(
            select(func.count(GridOrder.id)).where(
                and_(
                    GridOrder.strategy_id == strategy_id,
                    GridOrder.buy_status == OrderStatus.PENDING,
                )
            )
        )
        active_buy_orders = active_buy_result.scalar() or 0

        active_tp_result = await db.execute(
            select(func.count(GridOrder.id)).where(
                and_(
                    GridOrder.strategy_id == strategy_id,
                    GridOrder.tp_status == OrderStatus.PENDING,
                )
            )
        )
        active_tp_orders = active_tp_result.scalar() or 0

        # Last activity
        last_fill_result = await db.execute(
            select(Fill)
            .where(Fill.strategy_id == strategy_id)
            .order_by(Fill.exchange_timestamp.desc())
        )
        last_fill = last_fill_result.first()

        last_activity = last_fill.exchange_timestamp.isoformat() if last_fill else None

        # Get strategy stats if available
        strategy_stats_result = await db.execute(
            select(StatsStrategy).where(StatsStrategy.strategy_id == strategy_id)
        )
        strategy_stats = strategy_stats_result.first()

        pnl_total = float(strategy_stats.realized_pnl) if strategy_stats else 0.0
        roi_pct = float(strategy_stats.roi_pct) if strategy_stats else 0.0

        return StrategyStats(
            strategy_id=strategy.id,
            strategy_name=strategy.name,
            symbol=strategy.symbol,
            status=strategy.status,
            levels_count=levels_count,
            capital_usdt=float(strategy.capital_usdt),
            capital_per_level=float(strategy.capital_usdt / levels_count)
            if levels_count > 0
            else 0.0,
            pnl_total=pnl_total,
            pnl_24h=0.0,  # Would calculate from recent fills
            pnl_7d=0.0,
            roi_pct=roi_pct,
            total_fills=total_fills,
            buy_fills=fill_counts_dict.get("buy", 0),
            sell_fills=fill_counts_dict.get("sell", 0),
            cycles_completed=int(cycles_completed),
            active_buy_orders=active_buy_orders,
            active_tp_orders=active_tp_orders,
            created_at=strategy.created_at.isoformat(),
            started_at=strategy.started_at.isoformat() if strategy.started_at else None,
            last_activity=last_activity,
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            "Failed to get strategy stats", strategy_id=strategy_id, error=str(e)
        )
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/events", response_model=List[EventResponse])
async def get_events(
    strategy_id: Optional[int] = Query(None, description="Filter by strategy ID"),
    event_type: Optional[str] = Query(None, description="Filter by event type"),
    level: Optional[str] = Query(None, description="Filter by event level"),
    limit: int = Query(50, ge=1, le=200, description="Limit results"),
    offset: int = Query(0, ge=0, description="Offset for pagination"),
    db: AsyncSession = Depends(get_db),
) -> List[EventResponse]:
    """Get system and strategy events

    Returns paginated list of events with optional filtering.
    """
    try:
        query = select(Event).options(selectinload(Event.strategy))

        if strategy_id:
            query = query.where(Event.strategy_id == strategy_id)

        if event_type:
            query = query.where(Event.event_type == event_type)

        if level:
            query = query.where(Event.level == level)

        query = query.order_by(Event.created_at.desc()).offset(offset).limit(limit)
        result = await db.execute(query)
        events = result.scalars().all()

        # Prepare response with enhanced formatting
        response_events = []
        for event in events:
            # Determine icon type based on event type and level
            icon_type = "info"  # default
            if hasattr(event.level, "value"):
                level_str = event.level.value.lower()
            else:
                level_str = str(event.level).lower()
                
            if level_str == "error":
                icon_type = "error"
            elif level_str == "warning":
                icon_type = "warning"
            elif level_str == "success" or "fill" in str(event.event_type).lower():
                icon_type = "success"
            
            # Format display title and details
            event_type_str = (
                event.event_type.value
                if hasattr(event.event_type, "value")
                else str(event.event_type)
            )
            
            display_title = event.message
            display_details = ""
            
            # Enhance display based on event type
            if "fill" in event_type_str.lower():
                if event.details_dict:
                    price = event.details_dict.get("price", "")
                    quantity = event.details_dict.get("quantity", "")
                    side = event.details_dict.get("side", "")
                    if price and side:
                        display_details = f"{side.upper()} @ ${price}"
                        if quantity:
                            display_details += f" - Qty: {quantity}"
            elif "strategy" in event_type_str.lower():
                display_details = event.strategy.symbol if event.strategy else ""
                if event.details_dict and event.details_dict.get("capital"):
                    display_details += f" - ${event.details_dict['capital']} kapitał"
            
            # Calculate relative time
            relative_time = ""
            if event.created_at:
                now = datetime.utcnow()
                time_diff = now - event.created_at
                
                if time_diff.days > 0:
                    relative_time = f"{time_diff.days} dni temu"
                elif time_diff.seconds > 3600:
                    hours = time_diff.seconds // 3600
                    relative_time = f"{hours} godzin temu"
                elif time_diff.seconds > 60:
                    minutes = time_diff.seconds // 60
                    relative_time = f"{minutes} minut temu"
                else:
                    relative_time = "przed chwilą"
            
            response = EventResponse(
                id=event.id,
                strategy_id=event.strategy_id,
                strategy_name=event.strategy.name if event.strategy else None,
                symbol=event.strategy.symbol if event.strategy else None,
                event_type=event_type_str,
                level=level_str,
                message=event.message,
                details=event.details_dict,
                icon_type=icon_type,
                display_title=display_title,
                display_details=display_details,
                timestamp=event.created_at.isoformat() if event.created_at else None,
                relative_time=relative_time,
            )
            response_events.append(response)

        return response_events

    except Exception as e:
        logger.error("Failed to get events", error=str(e))
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/performance")
async def get_performance_metrics(
    strategy_id: Optional[int] = Query(None, description="Filter by strategy"),
    days: int = Query(30, ge=1, le=365, description="Number of days"),
    db: AsyncSession = Depends(get_db),
) -> Dict[str, Any]:
    """Get performance statistics over time

    Returns time-series performance data for analysis.
    """
    try:
        end_date = datetime.utcnow().date()
        start_date = end_date - timedelta(days=days)

        query = select(StatsDaily)

        if strategy_id:
            query = query.where(StatsDaily.strategy_id == strategy_id)

        query = query.where(
            and_(StatsDaily.date >= start_date, StatsDaily.date <= end_date)
        ).order_by(StatsDaily.date)

        result = await db.execute(query)
        daily_stats = result.scalars().all()

        # Aggregate data
        performance_data = []
        cumulative_pnl = 0.0

        for stat in daily_stats:
            cumulative_pnl += float(stat.realized_pnl)

            performance_data.append(
                {
                    "date": stat.date.isoformat(),
                    "strategy_id": stat.strategy_id,
                    "daily_pnl": float(stat.realized_pnl),
                    "cumulative_pnl": cumulative_pnl,
                    "fills_count": stat.fills_count,
                    "buy_fills": stat.buy_fills,
                    "sell_fills": stat.sell_fills,
                    "volume_usdt": float(stat.volume_usdt),
                    "fees_paid": float(stat.fees_paid),
                }
            )

        # Calculate summary metrics
        total_pnl = sum(float(stat.realized_pnl) for stat in daily_stats)
        total_volume = sum(float(stat.volume_usdt) for stat in daily_stats)
        total_fees = sum(float(stat.fees_paid) for stat in daily_stats)
        total_fills = sum(stat.fills_count for stat in daily_stats)

        profitable_days = len([stat for stat in daily_stats if stat.realized_pnl > 0])
        total_days = len(daily_stats)
        win_rate = (profitable_days / total_days * 100) if total_days > 0 else 0

        return {
            "period": {
                "start_date": start_date.isoformat(),
                "end_date": end_date.isoformat(),
                "days": days,
            },
            "summary": {
                "total_pnl": total_pnl,
                "total_volume": total_volume,
                "total_fees": total_fees,
                "total_fills": total_fills,
                "profitable_days": profitable_days,
                "total_days": total_days,
                "win_rate_pct": round(win_rate, 2),
                "avg_daily_pnl": round(total_pnl / total_days, 4)
                if total_days > 0
                else 0,
            },
            "daily_data": performance_data,
        }

    except Exception as e:
        logger.error("Failed to get performance stats", error=str(e))
        raise HTTPException(status_code=500, detail="Internal server error")


class TopPerformerResponse(BaseModel):
    """Top performer response"""
    strategy_id: int
    strategy_name: str
    symbol: str
    status: str
    pnl_total: float
    roi_pct: float
    cycles_completed: int
    capital_usdt: float
    started_at: Optional[str] = None


@router.get("/top-performers", response_model=Dict[str, List[TopPerformerResponse]])
async def get_top_performers(
    limit: int = Query(5, ge=1, le=20, description="Number of performers to return"),
    db: AsyncSession = Depends(get_db),
) -> Dict[str, List[TopPerformerResponse]]:
    """
    Get top and bottom performing strategies
    
    Returns the best and worst performing strategies by total PnL and ROI.
    """
    try:
        # Top performers by PnL
        top_pnl_query = (
            select(
                Strategy.id,
                Strategy.name,
                Strategy.symbol,
                Strategy.status,
                Strategy.capital_usdt,
                Strategy.started_at,
                func.sum(Fill.realized_pnl).label("total_pnl"),
                func.sum(GridOrder.cycles_completed).label("cycles_completed")
            )
            .select_from(Strategy)
            .join(Fill, Strategy.id == Fill.strategy_id, isouter=True)
            .join(GridOrder, Strategy.id == GridOrder.strategy_id, isouter=True)
            .group_by(Strategy.id, Strategy.name, Strategy.symbol, Strategy.status, Strategy.capital_usdt, Strategy.started_at)
            .having(func.sum(Fill.realized_pnl) > 0)
            .order_by(func.sum(Fill.realized_pnl).desc())
            .limit(limit)
        )
        
        top_pnl_result = await db.execute(top_pnl_query)
        top_pnl_strategies = top_pnl_result.fetchall()
        
        # Bottom performers by PnL (but still positive or break-even)
        bottom_pnl_query = (
            select(
                Strategy.id,
                Strategy.name,
                Strategy.symbol,
                Strategy.status,
                Strategy.capital_usdt,
                Strategy.started_at,
                func.sum(Fill.realized_pnl).label("total_pnl"),
                func.sum(GridOrder.cycles_completed).label("cycles_completed")
            )
            .select_from(Strategy)
            .join(Fill, Strategy.id == Fill.strategy_id, isouter=True)
            .join(GridOrder, Strategy.id == GridOrder.strategy_id, isouter=True)
            .group_by(Strategy.id, Strategy.name, Strategy.symbol, Strategy.status, Strategy.capital_usdt, Strategy.started_at)
            .having(func.sum(Fill.realized_pnl) >= 0)
            .order_by(func.sum(Fill.realized_pnl).asc())
            .limit(limit)
        )
        
        bottom_pnl_result = await db.execute(bottom_pnl_query)
        bottom_pnl_strategies = bottom_pnl_result.fetchall()
        
        def create_performer_response(strategy_data) -> TopPerformerResponse:
            total_pnl = float(strategy_data.total_pnl or 0.0)
            capital = float(strategy_data.capital_usdt)
            roi_pct = (total_pnl / capital * 100) if capital > 0 else 0.0
            
            return TopPerformerResponse(
                strategy_id=strategy_data.id,
                strategy_name=strategy_data.name,
                symbol=strategy_data.symbol,
                status=strategy_data.status,
                pnl_total=total_pnl,
                roi_pct=round(roi_pct, 2),
                cycles_completed=int(strategy_data.cycles_completed or 0),
                capital_usdt=capital,
                started_at=strategy_data.started_at.isoformat() if strategy_data.started_at else None
            )
        
        top_performers = [create_performer_response(s) for s in top_pnl_strategies]
        bottom_performers = [create_performer_response(s) for s in bottom_pnl_strategies]
        
        return {
            "top_performers": top_performers,
            "bottom_performers": bottom_performers
        }
        
    except Exception as e:
        logger.error("Failed to get top performers", error=str(e))
        raise HTTPException(status_code=500, detail="Internal server error")


class ActiveStrategyResponse(BaseModel):
    """Active strategy response for dashboard"""
    id: int
    name: str
    symbol: str
    status: str
    capital_usdt: float
    pnl_total: float
    pnl_24h: float
    roi_pct: float
    cycles_completed: int
    active_levels: int
    total_levels: int
    performance_pct: float
    
    
@router.get("/active-strategies", response_model=List[ActiveStrategyResponse])
async def get_active_strategies(
    limit: int = Query(10, ge=1, le=50, description="Number of strategies to return"),
    db: AsyncSession = Depends(get_db),
) -> List[ActiveStrategyResponse]:
    """
    Get active strategies for dashboard overview
    
    Returns list of active strategies with key metrics for dashboard display.
    """
    try:
        from ....infrastructure.persistence.models.strategy import StrategyStatus
        
        # Query active strategies with aggregated data
        query = (
            select(
                Strategy.id,
                Strategy.name,
                Strategy.symbol,
                Strategy.status,
                Strategy.capital_usdt,
                func.sum(Fill.realized_pnl).label("total_pnl"),
                func.sum(GridOrder.cycles_completed).label("cycles_completed"),
                func.count(GridOrder.id).label("total_levels"),
                func.sum(
                    func.case(
                        (GridOrder.buy_status == OrderStatus.FILLED, 1),
                        (GridOrder.tp_status == OrderStatus.FILLED, 1),
                        else_=0
                    )
                ).label("active_levels")
            )
            .select_from(Strategy)
            .join(Fill, Strategy.id == Fill.strategy_id, isouter=True)
            .join(GridOrder, Strategy.id == GridOrder.strategy_id, isouter=True)
            .where(Strategy.status == StrategyStatus.ACTIVE)
            .group_by(Strategy.id, Strategy.name, Strategy.symbol, Strategy.status, Strategy.capital_usdt)
            .order_by(func.sum(Fill.realized_pnl).desc())
            .limit(limit)
        )
        
        result = await db.execute(query)
        strategies = result.fetchall()
        
        # Calculate PnL 24h for each strategy
        now = datetime.utcnow()
        yesterday = now - timedelta(days=1)
        
        response_strategies = []
        for strategy in strategies:
            # Get 24h PnL
            pnl_24h_result = await db.execute(
                select(func.sum(Fill.realized_pnl)).where(
                    and_(
                        Fill.strategy_id == strategy.id,
                        Fill.timestamp >= yesterday
                    )
                )
            )
            pnl_24h = float(pnl_24h_result.scalar() or 0.0)
            
            total_pnl = float(strategy.total_pnl or 0.0)
            capital = float(strategy.capital_usdt)
            roi_pct = (total_pnl / capital * 100) if capital > 0 else 0.0
            performance_pct = roi_pct  # For now, use ROI as performance
            
            response_strategies.append(ActiveStrategyResponse(
                id=strategy.id,
                name=strategy.name,
                symbol=strategy.symbol,
                status=strategy.status,
                capital_usdt=capital,
                pnl_total=total_pnl,
                pnl_24h=pnl_24h,
                roi_pct=round(roi_pct, 2),
                cycles_completed=int(strategy.cycles_completed or 0),
                active_levels=int(strategy.active_levels or 0),
                total_levels=int(strategy.total_levels or 0),
                performance_pct=round(performance_pct, 2)
            ))
        
        return response_strategies
        
    except Exception as e:
        logger.error("Failed to get active strategies", error=str(e))
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/fills")
async def get_fills(
    strategy_id: Optional[int] = Query(None, description="Filter by strategy ID"),
    side: Optional[str] = Query(None, description="Filter by side (buy/sell)"),
    limit: int = Query(100, ge=1, le=500, description="Limit results"),
    offset: int = Query(0, ge=0, description="Offset for pagination"),
    db: AsyncSession = Depends(get_db),
) -> Dict[str, Any]:
    """Get trading fills

    Returns paginated list of executed trades with optional filtering.
    """
    try:
        query = select(Fill).join(Strategy, Fill.strategy_id == Strategy.id)

        if strategy_id:
            query = query.where(Fill.strategy_id == strategy_id)

        if side:
            query = query.where(Fill.side == side)

        query = query.order_by(Fill.timestamp.desc()).offset(offset).limit(limit)
        result = await db.execute(query)
        fills = result.scalars().all()

        # Prepare response
        fills_data = []
        for fill in fills:
            fill_data = {
                "id": fill.id,
                "exchange_order_id": fill.exchange_order_id,
                "strategy_id": fill.strategy_id,
                "strategy_name": fill.strategy.name,
                "grid_order_id": fill.grid_order_id,
                "side": fill.side,
                "price": float(fill.price),
                "quantity": float(fill.qty),
                "notional_value": float(fill.notional_value),
                "fee": float(fill.fee),
                "fee_asset": fill.fee_asset,
                "net_value": float(fill.net_value),
                "timestamp": fill.timestamp.isoformat(),
            }
            fills_data.append(fill_data)

        return {
            "fills": fills_data,
            "total_count": len(fills_data),
            "has_more": len(fills_data) == limit,
        }

    except Exception as e:
        logger.error("Failed to get fills", error=str(e))
        raise HTTPException(status_code=500, detail="Internal server error")
