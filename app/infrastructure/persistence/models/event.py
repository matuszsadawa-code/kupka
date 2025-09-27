"""
Event model for system and strategy events logging
"""
import json
from enum import Enum
from typing import Any, Dict, Optional

from sqlalchemy import Column
from sqlalchemy import Enum as SQLEnum
from sqlalchemy import ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import BaseModel


class EventType(str, Enum):
    """Event type enumeration"""

    STRATEGY_CREATED = "strategy_created"
    STRATEGY_STARTED = "strategy_started"
    STRATEGY_PAUSED = "strategy_paused"
    STRATEGY_STOPPED = "strategy_stopped"
    STRATEGY_ERROR = "strategy_error"

    ORDER_PLACED = "order_placed"
    ORDER_FILLED = "order_filled"
    ORDER_CANCELLED = "order_cancelled"
    ORDER_EXPIRED = "order_expired"
    ORDER_ERROR = "order_error"

    GRID_LEVEL_COMPLETED = "grid_level_completed"
    GRID_LEVEL_RESET = "grid_level_reset"

    EXCHANGE_ERROR = "exchange_error"
    EXCHANGE_RECONNECT = "exchange_reconnect"

    SYSTEM_ERROR = "system_error"
    SYSTEM_WARNING = "system_warning"
    SYSTEM_INFO = "system_info"


class EventLevel(str, Enum):
    """Event level enumeration"""

    DEBUG = "debug"
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class Event(BaseModel):
    """
    System and strategy events logging

    Provides audit trail and debugging information for all system activities.
    """

    __tablename__ = "events"

    # Event classification
    event_type: Mapped[EventType] = mapped_column(SQLEnum(EventType), nullable=False, index=True)
    level: Mapped[EventLevel] = mapped_column(SQLEnum(EventLevel), nullable=False, index=True)

    # Event content
    message: Mapped[str] = mapped_column(String(500), nullable=False)
    details = Column(Text, nullable=True)  # JSON string for additional data

    # Context
    strategy_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("strategies.id"), nullable=True, index=True
    )
    grid_order_id = Column(
        Integer, ForeignKey("grid_orders.id"), nullable=True, index=True
    )
    exchange_order_id = Column(String(100), nullable=True, index=True)

    # Source information
    source = Column(
        String(100), nullable=True
    )  # Module/service that generated the event
    user_id = Column(String(100), nullable=True)  # Future: user identification

    # Relationships
    strategy = relationship("Strategy", back_populates="events")

    # Indexes for performance
    __table_args__ = (
        Index("idx_event_strategy_type", "strategy_id", "event_type"),
        Index("idx_event_level_created", "level", "created_at"),
        Index("idx_event_type_created", "event_type", "created_at"),
        Index("idx_event_created_desc", "created_at"),
    )

    @property
    def details_dict(self) -> Optional[Dict[str, Any]]:
        """Parse details JSON string to dictionary"""
        if self.details:
            try:
                return json.loads(self.details)  # type: ignore
            except json.JSONDecodeError:
                return None
        return None

    @details_dict.setter
    def details_dict(self, value: Optional[Dict[str, Any]]) -> None:
        """Set details from dictionary"""
        if value is not None:
            self.details = json.dumps(value, default=str)  # type: ignore
        else:
            self.details = None  # type: ignore

    @classmethod
    def create_strategy_event(
        cls,
        strategy_id: int,
        event_type: EventType,
        message: str,
        level: EventLevel = EventLevel.INFO,
        details: Optional[Dict[str, Any]] = None,
        source: Optional[str] = None,
    ) -> "Event":
        """Create a strategy-related event"""
        event = cls(
            event_type=event_type,
            level=level,
            message=message,
            strategy_id=strategy_id,
            source=source,
        )
        if details:
            event.details_dict = details
        return event

    @classmethod
    def create_order_event(
        cls,
        strategy_id: int,
        grid_order_id: Optional[int],
        exchange_order_id: str,
        event_type: EventType,
        message: str,
        level: EventLevel = EventLevel.INFO,
        details: Optional[Dict[str, Any]] = None,
        source: Optional[str] = None,
    ) -> "Event":
        """Create an order-related event"""
        event = cls(
            event_type=event_type,
            level=level,
            message=message,
            strategy_id=strategy_id,
            grid_order_id=grid_order_id,
            exchange_order_id=exchange_order_id,
            source=source,
        )
        if details:
            event.details_dict = details
        return event

    @classmethod
    def create_system_event(
        cls,
        event_type: EventType,
        message: str,
        level: EventLevel = EventLevel.INFO,
        details: Optional[Dict[str, Any]] = None,
        source: Optional[str] = None,
    ) -> "Event":
        """Create a system-level event"""
        event = cls(event_type=event_type, level=level, message=message, source=source)
        if details:
            event.details_dict = details
        return event

    def __repr__(self) -> str:
        return (
            f"<Event(id={self.id}, type={self.event_type}, "
            f"level={self.level}, strategy_id={self.strategy_id}, "
            f"created_at={self.created_at})>"
        )
