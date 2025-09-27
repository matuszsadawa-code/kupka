"""
Strategy Domain Events

Events that represent significant business occurrences in the strategy domain.
"""
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Dict, Optional


@dataclass(frozen=True)
class DomainEvent:
    """Base class for all domain events"""

    occurred_at: datetime
    event_id: str

    def __post_init__(self) -> None:
        if not self.occurred_at:
            object.__setattr__(self, "occurred_at", datetime.now(timezone.utc))


@dataclass(frozen=True)
class StrategyEvent(DomainEvent):
    """Base class for strategy-related events"""

    strategy_id: int
    symbol: str


@dataclass(frozen=True)
class StrategyCreated(StrategyEvent):
    """Event raised when a new strategy is created"""

    strategy_name: str
    capital_usdt: float
    peak_price: float
    step_pct: float
    range_pct: float
    tp_pct: float


@dataclass(frozen=True)
class StrategyActivated(StrategyEvent):
    """Event raised when a strategy is activated"""

    pass


@dataclass(frozen=True)
class StrategyPaused(StrategyEvent):
    """Event raised when a strategy is paused"""

    reason: Optional[str] = None


@dataclass(frozen=True)
class StrategyStopped(StrategyEvent):
    """Event raised when a strategy is stopped"""

    reason: Optional[str] = None


@dataclass(frozen=True)
class StrategyError(StrategyEvent):
    """Event raised when a strategy encounters an error"""

    error_message: str
    error_details: Optional[Dict[str, Any]] = None


@dataclass(frozen=True)
class StrategyUpdated(StrategyEvent):
    """Event raised when a strategy is updated"""

    updated_fields: Dict[str, Any]
    previous_values: Dict[str, Any]


@dataclass(frozen=True)
class GridOrderFilled(StrategyEvent):
    """Event raised when a grid order is filled"""

    order_id: str
    level_index: int
    side: str  # 'buy' or 'sell'
    price: float
    quantity: float
    fee: float


@dataclass(frozen=True)
class TakeProfitExecuted(StrategyEvent):
    """Event raised when a take profit order is executed"""

    order_id: str
    level_index: int
    entry_price: float
    exit_price: float
    quantity: float
    profit: float
    fee: float


@dataclass(frozen=True)
class GridLevelRenewed(StrategyEvent):
    """Event raised when a grid level is renewed after TP execution"""

    level_index: int
    level_price: float
    cycles_completed: int
