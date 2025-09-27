"""
Fill model for tracking order executions
"""
from decimal import Decimal
from enum import Enum

from sqlalchemy import Column, DateTime
from sqlalchemy import Enum as SQLEnum
from sqlalchemy import ForeignKey, Index, Integer, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import BaseModel


class OrderSide(str, Enum):
    """Order side enumeration"""

    BUY = "buy"
    SELL = "sell"


class Fill(BaseModel):
    """
    Order fill/execution tracking

    Records every fill from the exchange for audit trail and PnL calculation.
    """

    __tablename__ = "fills"

    # Exchange information
    exchange_order_id = Column(String(100), nullable=False, index=True)
    exchange_fill_id = Column(
        String(100), nullable=True, index=True
    )  # Some exchanges provide fill ID

    # Foreign keys
    strategy_id = Column(
        Integer, ForeignKey("strategies.id"), nullable=False, index=True
    )
    grid_order_id = Column(
        Integer, ForeignKey("grid_orders.id"), nullable=True, index=True
    )

    # Fill details
    side: Mapped[OrderSide] = mapped_column(SQLEnum(OrderSide), nullable=False)
    price = Column(Numeric(20, 8), nullable=False)
    qty = Column(Numeric(20, 8), nullable=False)

    # Fee information
    fee = Column(Numeric(20, 8), nullable=False, default=0)
    fee_asset = Column(String(10), nullable=True)  # Usually USDT

    # Timing
    exchange_timestamp = Column(
        DateTime(timezone=True), nullable=False
    )  # Exchange timestamp
    received_at = Column(
        DateTime(timezone=True), nullable=False
    )  # When we received the fill

    # Additional metadata
    is_maker = Column(String(10), nullable=True)  # maker/taker info if available
    order_type = Column(String(20), nullable=True)  # limit/market/etc

    # Relationships
    strategy = relationship("Strategy", back_populates="fills")
    grid_order = relationship("GridOrder", back_populates="fills")

    # Indexes for performance
    __table_args__ = (
        Index("idx_fill_strategy_timestamp", "strategy_id", "exchange_timestamp"),
        Index("idx_fill_grid_order_side", "grid_order_id", "side"),
        Index("idx_fill_exchange_order", "exchange_order_id"),
        Index("idx_fill_timestamp", "exchange_timestamp"),
    )

    @property
    def notional_value(self) -> Decimal:
        """Calculate notional value of the fill"""
        return self.price * self.qty  # type: ignore

    @property
    def net_value(self) -> Decimal:
        """Calculate net value after fees"""
        if self.side == OrderSide.BUY:
            return self.notional_value + self.fee  # type: ignore  # Cost including fee
        else:
            return self.notional_value - self.fee  # type: ignore  # Proceeds after fee

    @property
    def fee_rate(self) -> Decimal:
        """Calculate fee rate as percentage"""
        if self.notional_value > 0:
            return (self.fee / self.notional_value) * 100  # type: ignore
        return Decimal("0")

    def __repr__(self) -> str:
        return (
            f"<Fill(id={self.id}, strategy_id={self.strategy_id}, "
            f"side={self.side}, price={self.price}, qty={self.qty}, "
            f"timestamp={self.exchange_timestamp})>"
        )
