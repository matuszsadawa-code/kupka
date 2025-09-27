"""
Statistics models for performance tracking
"""
from decimal import Decimal
from typing import Optional

from sqlalchemy import (
    Column,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship

from .base import BaseModel


class StatsDaily(BaseModel):
    """
    Daily aggregated statistics

    Stores daily performance metrics for strategies and overall system.
    """

    __tablename__ = "stats_daily"

    # Date and scope
    date = Column(Date, nullable=False, index=True)
    strategy_id = Column(
        Integer, ForeignKey("strategies.id"), nullable=True, index=True
    )
    symbol = Column(
        String(20), nullable=True, index=True
    )  # For symbol-level aggregation

    # Trading metrics
    total_buy_orders = Column(Integer, default=0, nullable=False)
    total_sell_orders = Column(Integer, default=0, nullable=False)
    total_buy_volume = Column(Numeric(20, 8), default=0, nullable=False)
    total_sell_volume = Column(Numeric(20, 8), default=0, nullable=False)

    # PnL metrics
    realized_pnl = Column(Numeric(20, 8), default=0, nullable=False)
    fees_paid = Column(Numeric(20, 8), default=0, nullable=False)
    net_pnl = Column(
        Numeric(20, 8), default=0, nullable=False
    )  # realized_pnl - fees_paid

    # Grid metrics
    cycles_completed = Column(Integer, default=0, nullable=False)
    avg_cycle_duration_minutes = Column(Numeric(10, 2), nullable=True)

    # Price metrics
    min_price = Column(Numeric(20, 8), nullable=True)
    max_price = Column(Numeric(20, 8), nullable=True)
    avg_buy_price = Column(Numeric(20, 8), nullable=True)
    avg_sell_price = Column(Numeric(20, 8), nullable=True)

    # Performance metrics
    roi_pct = Column(Numeric(8, 4), nullable=True)
    win_rate_pct = Column(
        Numeric(8, 4), nullable=True
    )  # Percentage of profitable cycles

    # Relationships
    strategy = relationship("Strategy")

    # Constraints and indexes
    __table_args__ = (
        UniqueConstraint("date", "strategy_id", name="uq_stats_daily_date_strategy"),
        Index("idx_stats_daily_date_symbol", "date", "symbol"),
        Index("idx_stats_daily_strategy_date", "strategy_id", "date"),
    )

    @property
    def total_orders(self) -> int:
        """Total number of orders (buy + sell)"""
        return self.total_buy_orders + self.total_sell_orders  # type: ignore

    @property
    def total_volume(self) -> Decimal:
        """Total trading volume"""
        return self.total_buy_volume + self.total_sell_volume  # type: ignore

    @property
    def avg_order_size(self) -> Optional[Decimal]:
        """Average order size"""
        if self.total_orders > 0:
            return self.total_volume / self.total_orders  # type: ignore
        return None

    @property
    def fee_rate_pct(self) -> Optional[Decimal]:
        """Average fee rate as percentage"""
        if self.total_volume > 0:
            return (self.fees_paid / self.total_volume) * 100  # type: ignore
        return None

    def __repr__(self) -> str:
        return (
            f"<StatsDaily(id={self.id}, date={self.date}, "
            f"strategy_id={self.strategy_id}, pnl={self.realized_pnl})>"
        )


class StatsStrategy(BaseModel):
    """
    Strategy lifetime statistics

    Stores cumulative performance metrics for each strategy.
    """

    __tablename__ = "stats_strategy"

    # Strategy reference
    strategy_id = Column(
        Integer, ForeignKey("strategies.id"), nullable=False, unique=True, index=True
    )

    # Lifetime trading metrics
    total_buy_orders = Column(Integer, default=0, nullable=False)
    total_sell_orders = Column(Integer, default=0, nullable=False)
    total_buy_volume = Column(Numeric(20, 8), default=0, nullable=False)
    total_sell_volume = Column(Numeric(20, 8), default=0, nullable=False)

    # Lifetime PnL metrics
    total_realized_pnl = Column(Numeric(20, 8), default=0, nullable=False)
    total_fees_paid = Column(Numeric(20, 8), default=0, nullable=False)
    total_net_pnl = Column(Numeric(20, 8), default=0, nullable=False)

    # Grid performance
    total_cycles_completed = Column(Integer, default=0, nullable=False)
    successful_cycles = Column(Integer, default=0, nullable=False)
    avg_cycle_duration_minutes = Column(Numeric(10, 2), nullable=True)

    # Best/worst performance
    best_cycle_pnl = Column(Numeric(20, 8), nullable=True)
    worst_cycle_pnl = Column(Numeric(20, 8), nullable=True)
    best_daily_pnl = Column(Numeric(20, 8), nullable=True)
    worst_daily_pnl = Column(Numeric(20, 8), nullable=True)

    # Risk metrics
    max_drawdown_pct = Column(Numeric(8, 4), nullable=True)
    max_drawdown_date = Column(Date, nullable=True)

    # Timing
    first_trade_at = Column(DateTime(timezone=True), nullable=True)
    last_trade_at = Column(DateTime(timezone=True), nullable=True)

    # Current state
    current_unrealized_pnl = Column(Numeric(20, 8), default=0, nullable=False)
    active_buy_orders = Column(Integer, default=0, nullable=False)
    active_sell_orders = Column(Integer, default=0, nullable=False)

    # Relationships
    strategy = relationship("Strategy")

    @property
    def total_orders(self) -> int:
        """Total number of orders"""
        return self.total_buy_orders + self.total_sell_orders  # type: ignore

    @property
    def total_volume(self) -> Decimal:
        """Total trading volume"""
        return self.total_buy_volume + self.total_sell_volume  # type: ignore

    @property
    def win_rate_pct(self) -> Optional[Decimal]:
        """Win rate percentage"""
        if self.total_cycles_completed > 0:
            return (self.successful_cycles / self.total_cycles_completed) * 100  # type: ignore
        return None

    @property
    def avg_pnl_per_cycle(self) -> Optional[Decimal]:
        """Average PnL per cycle"""
        if self.total_cycles_completed > 0:
            return self.total_realized_pnl / self.total_cycles_completed  # type: ignore
        return None

    @property
    def roi_pct(self) -> Optional[Decimal]:
        """Return on investment percentage"""
        if (
            hasattr(self, "strategy")
            and self.strategy
            and self.strategy.capital_usdt > 0
        ):
            return (self.total_realized_pnl / self.strategy.capital_usdt) * 100  # type: ignore
        return None

    @property
    def trading_days(self) -> Optional[int]:
        """Number of trading days"""
        if self.first_trade_at and self.last_trade_at:
            return (self.last_trade_at.date() - self.first_trade_at.date()).days + 1  # type: ignore
        return None

    def __repr__(self) -> str:
        return (
            f"<StatsStrategy(id={self.id}, strategy_id={self.strategy_id}, "
            f"total_pnl={self.total_realized_pnl}, "
            f"cycles={self.total_cycles_completed})>"
        )
