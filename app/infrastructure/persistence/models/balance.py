"""
Balance history models for tracking USDT futures balance changes
"""
from decimal import Decimal
from typing import Optional

from sqlalchemy import (
    Column,
    DateTime,
    Index,
    Numeric,
    String,
    UniqueConstraint,
)
from sqlalchemy.sql import func

from .base import BaseModel


class BalanceHistory(BaseModel):
    """
    USDT Futures balance history tracking
    
    Stores periodic snapshots of USDT futures balance to track
    profit/loss changes over time, excluding deposits/withdrawals.
    """

    __tablename__ = "balance_history"

    # Timestamp of balance snapshot
    timestamp = Column(
        DateTime(timezone=True), 
        nullable=False, 
        index=True, 
        default=func.now()
    )
    
    # Balance data from BingX Futures
    total_balance = Column(
        Numeric(20, 8), 
        nullable=False, 
        comment="Total USDT balance"
    )
    available_balance = Column(
        Numeric(20, 8), 
        nullable=False, 
        comment="Available USDT balance"
    )
    position_margin = Column(
        Numeric(20, 8), 
        default=0, 
        nullable=False, 
        comment="Position margin"
    )
    order_margin = Column(
        Numeric(20, 8), 
        default=0, 
        nullable=False, 
        comment="Order margin"
    )
    
    # Calculated fields
    balance_change = Column(
        Numeric(20, 8), 
        nullable=True, 
        comment="Change from previous snapshot"
    )
    balance_change_pct = Column(
        Numeric(8, 4), 
        nullable=True, 
        comment="Percentage change from previous"
    )
    
    # Source tracking
    source = Column(
        String(50), 
        default="bingx_futures", 
        nullable=False, 
        comment="Data source"
    )
    
    # Constraints and indexes
    __table_args__ = (
        Index("idx_balance_history_timestamp", "timestamp"),
        Index("idx_balance_history_source_timestamp", "source", "timestamp"),
    )

    @property
    def used_margin(self) -> Decimal:
        """Total margin in use (position + order)"""
        return self.position_margin + self.order_margin  # type: ignore

    @property
    def margin_ratio_pct(self) -> Optional[Decimal]:
        """Margin usage ratio as percentage"""
        if self.total_balance > 0:
            return (self.used_margin / self.total_balance) * 100
        return None

    def __repr__(self) -> str:
        return (
            f"<BalanceHistory(id={self.id}, timestamp={self.timestamp}, "
            f"total_balance={self.total_balance}, "
            f"change={self.balance_change})>"
        )


class BalanceSummary(BaseModel):
    """
    Balance summary for different time periods
    
    Stores pre-calculated balance changes for common time periods
    to optimize dashboard queries.
    """

    __tablename__ = "balance_summary"

    # Time period identifier
    period_type = Column(
        String(20), 
        nullable=False, 
        index=True, 
        comment="Period type: 1d, 7d, 30d, etc."
    )
    period_start = Column(
        DateTime(timezone=True), 
        nullable=False, 
        index=True
    )
    period_end = Column(
        DateTime(timezone=True), 
        nullable=False, 
        index=True
    )
    
    # Balance at period start and end
    start_balance = Column(Numeric(20, 8), nullable=False)
    end_balance = Column(Numeric(20, 8), nullable=False)
    
    # Calculated changes
    balance_change = Column(Numeric(20, 8), nullable=False)
    balance_change_pct = Column(Numeric(8, 4), nullable=False)
    
    # Additional metrics
    min_balance = Column(
        Numeric(20, 8), 
        nullable=True, 
        comment="Minimum balance in period"
    )
    max_balance = Column(
        Numeric(20, 8), 
        nullable=True, 
        comment="Maximum balance in period"
    )
    avg_balance = Column(
        Numeric(20, 8), 
        nullable=True, 
        comment="Average balance in period"
    )
    
    # Volatility metrics
    balance_volatility = Column(
        Numeric(8, 4), 
        nullable=True, 
        comment="Balance volatility percentage"
    )
    max_drawdown_pct = Column(
        Numeric(8, 4), 
        nullable=True, 
        comment="Maximum drawdown in period"
    )
    
    # Source tracking
    source = Column(String(50), default="bingx_futures", nullable=False)
    
    # Constraints and indexes
    __table_args__ = (
        UniqueConstraint(
            "period_type", 
            "period_start", 
            "source", 
            name="uq_balance_summary_period"
        ),
        Index("idx_balance_summary_period_type", "period_type"),
        Index("idx_balance_summary_period_end", "period_end"),
    )

    @property
    def period_duration_hours(self) -> Optional[float]:
        """Duration of the period in hours"""
        if self.period_start and self.period_end:
            delta = self.period_end - self.period_start
            return float(delta.total_seconds() / 3600)
        return None

    @property
    def is_profitable(self) -> bool:
        """Whether the period was profitable"""
        return self.balance_change > 0  # type: ignore

    def __repr__(self) -> str:
        return (
            f"<BalanceSummary(id={self.id}, "
            f"period_type={self.period_type}, "
            f"change={self.balance_change}, "
            f"change_pct={self.balance_change_pct})>"
        )
