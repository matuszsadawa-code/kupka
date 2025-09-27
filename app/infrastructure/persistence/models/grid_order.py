"""
Grid order model for individual grid levels
"""
from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import Optional

from sqlalchemy import Column, DateTime
from sqlalchemy import Enum as SQLEnum
from sqlalchemy import ForeignKey, Index, Integer, Numeric, String
from sqlalchemy.orm import relationship

from .base import BaseModel


class OrderStatus(str, Enum):
    """Order status enumeration"""

    PENDING = "pending"
    FILLED = "filled"
    CANCELLED = "cancelled"
    EXPIRED = "expired"
    IDLE = "idle"  # For TP orders not yet placed


class GridOrder(BaseModel):
    """
    Individual grid level order tracking

    Represents a single level in the grid with its BUY and TP orders.
    Tracks the complete lifecycle of orders at this level.
    """

    __tablename__ = "grid_orders"

    # Foreign key to strategy
    strategy_id = Column(
        Integer, ForeignKey("strategies.id"), nullable=False, index=True
    )

    # Grid level info
    level_index = Column(Integer, nullable=False)  # 0, 1, 2, ... (0 = peak)
    level_price = Column(Numeric(20, 8), nullable=False)  # Price for this level
    allocated_usdt = Column(
        Numeric(20, 8), nullable=False
    )  # Capital allocated to this level
    qty = Column(Numeric(20, 8), nullable=False)  # Quantity to buy/sell

    # BUY order tracking
    buy_order_id = Column(String(100), nullable=True, index=True)  # Exchange order ID
    buy_status = Column(  # type: ignore
        SQLEnum(OrderStatus), default=OrderStatus.PENDING, nullable=False
    )
    buy_filled_qty = Column(Numeric(20, 8), default=0, nullable=False)
    buy_avg_price = Column(Numeric(20, 8), nullable=True)
    buy_placed_at = Column(DateTime(timezone=True), nullable=True)
    buy_filled_at = Column(DateTime(timezone=True), nullable=True)

    # TP (Take Profit) order tracking
    tp_order_id = Column(String(100), nullable=True, index=True)
    tp_price = Column(Numeric(20, 8), nullable=True)  # Calculated TP price
    tp_status = Column(SQLEnum(OrderStatus), default=OrderStatus.IDLE, nullable=False)  # type: ignore
    tp_filled_qty = Column(Numeric(20, 8), default=0, nullable=False)
    tp_avg_price = Column(Numeric(20, 8), nullable=True)
    tp_placed_at = Column(DateTime(timezone=True), nullable=True)
    tp_filled_at = Column(DateTime(timezone=True), nullable=True)

    # Cycle tracking
    cycles_completed = Column(
        Integer, default=0, nullable=False
    )  # How many BUY->TP cycles
    last_event_at = Column(DateTime(timezone=True), nullable=True)

    # PnL tracking for this level
    realized_pnl = Column(Numeric(20, 8), default=0, nullable=False)
    fees_paid = Column(Numeric(20, 8), default=0, nullable=False)

    # Relationships
    strategy = relationship("Strategy", back_populates="grid_orders")
    fills = relationship(
        "Fill", back_populates="grid_order", cascade="all, delete-orphan"
    )

    # Indexes for performance
    __table_args__ = (
        Index("idx_grid_order_strategy_level", "strategy_id", "level_index"),
        Index("idx_grid_order_buy_status", "buy_status"),
        Index("idx_grid_order_tp_status", "tp_status"),
        Index("idx_grid_order_buy_id", "buy_order_id"),
        Index("idx_grid_order_tp_id", "tp_order_id"),
    )

    @property
    def is_buy_active(self) -> bool:
        """Check if BUY order is active (pending)"""
        return bool(self.buy_status == OrderStatus.PENDING)

    @property
    def is_tp_active(self) -> bool:
        """Check if TP order is active (pending)"""
        return bool(self.tp_status == OrderStatus.PENDING)

    @property
    def is_filled_waiting_tp(self) -> bool:
        """Check if BUY is filled and waiting for TP"""
        return bool(self.buy_status == OrderStatus.FILLED and self.tp_status in [
            OrderStatus.IDLE,
            OrderStatus.PENDING,
        ])

    @property
    def cycle_pnl(self) -> Decimal:
        """Calculate PnL for completed cycle (BUY -> TP)"""
        if (
            self.buy_avg_price
            and self.tp_avg_price
            and self.buy_filled_qty > 0
            and self.tp_filled_qty > 0
        ):
            gross_pnl = (self.tp_avg_price - self.buy_avg_price) * min(  # type: ignore
                self.buy_filled_qty, self.tp_filled_qty
            )
            return gross_pnl - self.fees_paid  # type: ignore
        return Decimal("0")

    @property
    def roi_pct(self) -> Optional[Decimal]:
        """Calculate ROI percentage for this level"""
        if self.allocated_usdt > 0:
            return (self.realized_pnl / self.allocated_usdt) * 100  # type: ignore
        return None

    def calculate_tp_price(self, tp_pct: Decimal) -> Decimal:
        """Calculate TP price based on buy average price"""
        if self.buy_avg_price:
            return self.buy_avg_price * (1 + tp_pct / 100)  # type: ignore
        return self.level_price * (1 + tp_pct / 100)  # type: ignore

    def reset_for_new_cycle(self) -> None:
        """Reset order for a new BUY cycle after TP completion"""
        self.buy_order_id = None  # type: ignore
        self.buy_status = OrderStatus.PENDING  # type: ignore
        self.buy_filled_qty = Decimal("0")  # type: ignore
        self.buy_avg_price = None  # type: ignore
        self.buy_placed_at = None  # type: ignore
        self.buy_filled_at = None  # type: ignore

        self.tp_order_id = None  # type: ignore
        self.tp_status = OrderStatus.IDLE  # type: ignore
        self.tp_filled_qty = Decimal("0")  # type: ignore
        self.tp_avg_price = None  # type: ignore
        self.tp_placed_at = None  # type: ignore
        self.tp_filled_at = None  # type: ignore

        self.cycles_completed += 1  # type: ignore
        self.last_event_at = datetime.utcnow()  # type: ignore

    def __repr__(self) -> str:
        return (
            f"<GridOrder(id={self.id}, strategy_id={self.strategy_id}, "
            f"level={self.level_index}, price={self.level_price}, "
            f"buy_status={self.buy_status}, tp_status={self.tp_status})>"
        )
