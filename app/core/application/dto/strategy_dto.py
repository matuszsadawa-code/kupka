"""
Data Transfer Objects for Strategy operations
"""
from datetime import datetime
from decimal import Decimal
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field, field_validator, ValidationInfo


class CreateStrategyRequest(BaseModel):
    """Request to create a new strategy"""

    name: str = Field(..., min_length=1, max_length=100, description="Strategy name")
    symbol: str = Field(
        ..., min_length=1, max_length=20, description="Trading symbol (e.g., BTC_USDT)"
    )
    peak_price: Decimal = Field(..., gt=0, description="Peak price in USDT")
    capital_usdt: Decimal = Field(..., gt=0, description="Total capital in USDT")
    step_pct: Decimal = Field(
        ..., gt=0, le=50, description="Step percentage between grid levels"
    )
    range_pct: Decimal = Field(
        ..., gt=0, le=90, description="Total range percentage from peak"
    )
    tp_pct: Decimal = Field(..., gt=0, le=20, description="Take profit percentage")
    leverage: Optional[int] = Field(1, ge=1, le=20, description="Leverage (default: 1)")
    notes: Optional[str] = Field(None, max_length=1000, description="Optional notes")

    @field_validator("range_pct")
    @classmethod
    def range_must_be_greater_than_step(cls, v: Decimal, info: ValidationInfo) -> Decimal:
        if "step_pct" in info.data and v <= info.data["step_pct"]:
            raise ValueError("Range percentage must be greater than step percentage")
        return v

    model_config = {
        "json_encoders": {Decimal: str}
    }


class UpdateStrategyRequest(BaseModel):
    """Request to update an existing strategy"""

    name: Optional[str] = Field(None, min_length=1, max_length=100)
    peak_price: Optional[Decimal] = Field(None, gt=0)
    capital_usdt: Optional[Decimal] = Field(None, gt=0)
    step_pct: Optional[Decimal] = Field(None, gt=0, le=50)
    range_pct: Optional[Decimal] = Field(None, gt=0, le=90)
    tp_pct: Optional[Decimal] = Field(None, gt=0, le=20)
    notes: Optional[str] = Field(None, max_length=1000)

    model_config = {
        "json_encoders": {Decimal: str}
    }


class StrategyResponse(BaseModel):
    """Strategy response DTO"""

    id: Optional[int]
    name: str
    symbol: str
    peak_price: float
    capital_usdt: float
    step_pct: float
    range_pct: float
    tp_pct: float
    leverage: int
    status: str
    started_at: Optional[datetime]
    stopped_at: Optional[datetime]
    created_at: Optional[datetime]
    updated_at: Optional[datetime]
    notes: Optional[str]


class GridCalculationRequest(BaseModel):
    """Request to calculate grid structure"""

    peak_price: Decimal = Field(..., gt=0)
    capital_usdt: Decimal = Field(..., gt=0)
    step_pct: Decimal = Field(..., gt=0, le=50)
    range_pct: Decimal = Field(..., gt=0, le=90)
    tp_pct: Decimal = Field(..., gt=0, le=20)

    @field_validator("range_pct")
    @classmethod
    def range_must_be_greater_than_step(cls, v: Decimal, info: ValidationInfo) -> Decimal:
        if "step_pct" in info.data and v <= info.data["step_pct"]:
            raise ValueError("Range percentage must be greater than step percentage")
        return v

    model_config = {
        "json_encoders": {Decimal: str}
    }


class GridLevelResponse(BaseModel):
    """Single grid level response"""

    index: int
    price: float
    allocated_usdt: float
    quantity: float
    tp_price: float


class GridCalculationResponse(BaseModel):
    """Grid calculation result"""

    levels: List[Dict[str, Any]]
    total_levels: int
    total_capital: float
    price_range: Dict[str, float]  # {"min_price": float, "max_price": float}
    estimated_max_drawdown: float


class StrategyListRequest(BaseModel):
    """Request to list strategies with filters"""

    status: Optional[str] = None
    symbol: Optional[str] = None
    limit: Optional[int] = Field(None, ge=1, le=100)
    offset: Optional[int] = Field(None, ge=0)


class StrategyStatsResponse(BaseModel):
    """Strategy statistics response"""

    strategy_id: int
    total_pnl: float
    pnl_24h: float
    total_trades: int
    win_rate: float
    avg_profit_per_trade: float
    cycles_completed: int
    active_buy_orders: int
    active_sell_orders: int
    last_activity: Optional[datetime]


class StrategyOverviewResponse(BaseModel):
    """Overview of all strategies"""

    total_strategies: int
    active_strategies: int
    paused_strategies: int
    total_capital_allocated: float
    total_pnl_24h: float
    total_active_orders: int
