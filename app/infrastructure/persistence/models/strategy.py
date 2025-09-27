"""
Strategy model for grid trading strategies
"""
from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import Optional, Dict, Any

from sqlalchemy import Column, DateTime
from sqlalchemy import Enum as SQLEnum
from sqlalchemy import Index, Integer, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import BaseModel


class StrategyStatus(str, Enum):
    """Strategy status enumeration"""

    DRAFT = "draft"
    ACTIVE = "active"
    PAUSED = "paused"
    STOPPED = "stopped"
    ERROR = "error"


class Strategy(BaseModel):
    """
    Grid trading strategy model

    Represents a single grid trading strategy with all parameters
    needed to calculate and execute the grid.
    """

    __tablename__ = "strategies"

    def to_dict(self) -> Dict[str, Any]:
        """Convert strategy model to dictionary for JSON serialization."""
        return {
            "id": self.id,
            "name": self.name,
            "symbol": self.symbol,
            "peak_price": str(self.peak_price),
            "capital_usdt": str(self.capital_usdt),
            "step_pct": str(self.step_pct),
            "range_pct": str(self.range_pct),
            "tp_pct": str(self.tp_pct),
            "leverage": self.leverage,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "status": self.status.value if self.status else None,
        }

    # Basic info
    name: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    symbol: Mapped[str] = mapped_column(String(20), nullable=False, index=True)  # e.g., BTC_USDT

    # Grid parameters
    peak_price: Mapped[Decimal] = mapped_column(Numeric(20, 8), nullable=False)  # Starting price (top of grid)
    capital_usdt: Mapped[Decimal] = mapped_column(Numeric(20, 8), nullable=False)  # Total capital allocated
    step_pct: Mapped[Decimal] = mapped_column(Numeric(8, 4), nullable=False)  # Step percentage between levels
    range_pct: Mapped[Decimal] = mapped_column(Numeric(8, 4), nullable=False)  # Total range percentage
    tp_pct: Mapped[Decimal] = mapped_column(Numeric(8, 4), nullable=False)  # Take profit percentage

    # Trading parameters
    leverage: Mapped[int] = mapped_column(Integer, default=1, nullable=False)

    # Status and lifecycle
    status: Mapped[StrategyStatus] = mapped_column(
        SQLEnum(StrategyStatus), default=StrategyStatus.DRAFT, nullable=False
    )
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    stopped_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    # Additional info
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Risk management
    max_drawdown_pct: Mapped[Optional[Decimal]] = mapped_column(Numeric(8, 4), nullable=True)
    stop_loss_pct: Mapped[Optional[Decimal]] = mapped_column(Numeric(8, 4), nullable=True)

    # Performance tracking
    total_realized_pnl: Mapped[Decimal] = mapped_column(Numeric(20, 8), default=0, nullable=False)
    total_fees_paid: Mapped[Decimal] = mapped_column(Numeric(20, 8), default=0, nullable=False)
    total_cycles_completed: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    # Relationships
    grid_orders = relationship(
        "GridOrder", back_populates="strategy", cascade="all, delete-orphan"
    )
    fills = relationship(
        "Fill", back_populates="strategy", cascade="all, delete-orphan"
    )
    events = relationship(
        "Event", back_populates="strategy", cascade="all, delete-orphan"
    )

    # Indexes for performance
    __table_args__ = (
        Index("idx_strategy_symbol_status", "symbol", "status"),
        Index("idx_strategy_status_created", "status", "created_at"),
    )

    @property
    def is_active(self) -> bool:
        """Check if strategy is currently active"""
        return self.status == StrategyStatus.ACTIVE  # type: ignore

    @property
    def is_editable(self) -> bool:
        """Check if strategy can be edited"""
        return self.status in [StrategyStatus.DRAFT, StrategyStatus.PAUSED]  # type: ignore

    @property
    def grid_levels_count(self) -> int:
        """Calculate number of grid levels"""
        if self.range_pct and self.step_pct:
            return int(self.range_pct / self.step_pct) + 1  # type: ignore
        return 0

    @property
    def capital_per_level(self) -> Decimal:
        """Calculate capital allocation per grid level"""
        if self.grid_levels_count > 0:
            return self.capital_usdt / self.grid_levels_count  # type: ignore
        return Decimal("0")

    @property
    def roi_pct(self) -> Optional[Decimal]:
        """Calculate ROI percentage"""
        if self.capital_usdt > 0:
            return (self.total_realized_pnl / self.capital_usdt) * 100  # type: ignore
        return None

    def __repr__(self) -> str:
        return (
            f"<Strategy(id={self.id}, name='{self.name}', "
            f"symbol='{self.symbol}', status='{self.status}')>"
        )
