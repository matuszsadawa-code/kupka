"""
Strategy domain entity
"""
from datetime import datetime, timezone
from decimal import Decimal
from enum import Enum
from typing import List, Optional

from .base import AggregateRoot, ValueObject


class StrategyStatus(str, Enum):
    """Strategy status enumeration"""

    DRAFT = "draft"
    ACTIVE = "active"
    PAUSED = "paused"
    STOPPED = "stopped"
    ERROR = "error"


class GridParameters(ValueObject):
    """Grid parameters value object"""

    def __init__(
        self,
        peak_price: Decimal,
        capital_usdt: Decimal,
        step_pct: Decimal,
        range_pct: Decimal,
        tp_pct: Decimal,
        leverage: int = 1,
    ):
        if peak_price <= 0:
            raise ValueError("Peak price must be positive")
        if capital_usdt <= 0:
            raise ValueError("Capital must be positive")
        if step_pct <= 0:
            raise ValueError("Step percentage must be positive")
        if range_pct <= 0:
            raise ValueError("Range percentage must be positive")
        if tp_pct <= 0:
            raise ValueError("Take profit percentage must be positive")
        if leverage < 1:
            raise ValueError("Leverage must be at least 1")

        self._peak_price = peak_price
        self._capital_usdt = capital_usdt
        self._step_pct = step_pct
        self._range_pct = range_pct
        self._tp_pct = tp_pct
        self._leverage = leverage

    @property
    def peak_price(self) -> Decimal:
        return self._peak_price

    @property
    def capital_usdt(self) -> Decimal:
        return self._capital_usdt

    @property
    def step_pct(self) -> Decimal:
        return self._step_pct

    @property
    def range_pct(self) -> Decimal:
        return self._range_pct

    @property
    def tp_pct(self) -> Decimal:
        return self._tp_pct

    @property
    def leverage(self) -> int:
        return self._leverage

    @property
    def levels_count(self) -> int:
        """Calculate number of grid levels"""
        return int(self._range_pct / self._step_pct) + 1

    @property
    def capital_per_level(self) -> Decimal:
        """Calculate capital allocation per level"""
        return self._capital_usdt / self.levels_count


class Strategy(AggregateRoot):
    """
    Strategy aggregate root

    Represents a trading strategy with its grid parameters, status, and lifecycle.
    Business rules and invariants enforced at the domain level.
    """

    def __init__(
        self,
        name: str,
        symbol: str,
        grid_params: GridParameters,
        id: Optional[int] = None,
        status: StrategyStatus = StrategyStatus.DRAFT,
        created_at: Optional[datetime] = None,
        updated_at: Optional[datetime] = None,
        started_at: Optional[datetime] = None,
        notes: Optional[str] = None,
    ):
        super().__init__(id)

        if not name or not name.strip():
            raise ValueError("Strategy name cannot be empty")
        if not symbol or not symbol.strip():
            raise ValueError("Symbol cannot be empty")

        self._name = name.strip()
        self._symbol = symbol.upper().strip()
        self._grid_params = grid_params
        self._status = status
        self._created_at = created_at or datetime.now(timezone.utc)
        self._updated_at = updated_at or datetime.now(timezone.utc)
        self._started_at = started_at
        self._notes = notes

    @property
    def name(self) -> str:
        return self._name

    @property
    def symbol(self) -> str:
        return self._symbol

    @property
    def grid_params(self) -> GridParameters:
        return self._grid_params

    @property
    def status(self) -> StrategyStatus:
        return self._status

    @property
    def created_at(self) -> datetime:
        return self._created_at

    @property
    def updated_at(self) -> datetime:
        return self._updated_at

    @property
    def started_at(self) -> Optional[datetime]:
        return self._started_at

    @property
    def notes(self) -> Optional[str]:
        return self._notes

    def update_name(self, name: str) -> None:
        """Update strategy name"""
        if not name or not name.strip():
            raise ValueError("Strategy name cannot be empty")

        self._name = name.strip()
        self._updated_at = datetime.now(timezone.utc)

    def update_grid_params(self, grid_params: GridParameters) -> None:
        """Update grid parameters"""
        if self._status not in [StrategyStatus.DRAFT, StrategyStatus.PAUSED]:
            raise ValueError(f"Cannot update grid params in {self._status} status")

        self._grid_params = grid_params
        self._updated_at = datetime.now(timezone.utc)

    def activate(self) -> None:
        """Activate strategy"""
        if self.id is None:
            raise ValueError("Cannot activate strategy without ID")
        if self._status not in [StrategyStatus.DRAFT, StrategyStatus.PAUSED]:
            raise ValueError(f"Cannot activate strategy in {self._status} status")

        self._status = StrategyStatus.ACTIVE
        if not self._started_at:
            self._started_at = datetime.now(timezone.utc)
        self._updated_at = datetime.now(timezone.utc)

        # Domain event
        from ..events import StrategyActivated

        now = datetime.now(timezone.utc)
        self.add_domain_event(StrategyActivated(
            occurred_at=now,
            event_id=f"strategy_activated_{self.id}_{int(now.timestamp())}",
            strategy_id=self.id,
            symbol=self._symbol
        ))

    def pause(self) -> None:
        """Pause strategy"""
        if self.id is None:
            raise ValueError("Cannot pause strategy without ID")
        if self._status != StrategyStatus.ACTIVE:
            raise ValueError(f"Cannot pause strategy in {self._status} status")

        self._status = StrategyStatus.PAUSED
        self._updated_at = datetime.now(timezone.utc)

        # Domain event
        from ..events import StrategyPaused

        now = datetime.now(timezone.utc)
        self.add_domain_event(StrategyPaused(
            occurred_at=now,
            event_id=f"strategy_paused_{self.id}_{int(now.timestamp())}",
            strategy_id=self.id,
            symbol=self._symbol
        ))

    def stop(self) -> None:
        """Stop strategy"""
        if self.id is None:
            raise ValueError("Cannot stop strategy without ID")
        if self._status in [StrategyStatus.STOPPED, StrategyStatus.ERROR]:
            raise ValueError(f"Strategy is already {self._status}")

        self._status = StrategyStatus.STOPPED
        self._updated_at = datetime.now(timezone.utc)

        # Domain event
        from ..events import StrategyStopped

        now = datetime.now(timezone.utc)
        self.add_domain_event(StrategyStopped(
            occurred_at=now,
            event_id=f"strategy_stopped_{self.id}_{int(now.timestamp())}",
            strategy_id=self.id,
            symbol=self._symbol
        ))

    def mark_error(self, error_message: str) -> None:
        """Mark strategy as error"""
        if self.id is None:
            raise ValueError("Cannot mark strategy as error without ID")
        self._status = StrategyStatus.ERROR
        self._updated_at = datetime.now(timezone.utc)

        # Domain event
        from ..events import StrategyError

        now = datetime.now(timezone.utc)
        self.add_domain_event(StrategyError(
            occurred_at=now,
            event_id=f"strategy_error_{self.id}_{int(now.timestamp())}",
            strategy_id=self.id,
            symbol=self._symbol,
            error_message=error_message
        ))

    def update_notes(self, notes: str) -> None:
        """Update strategy notes"""
        self._notes = notes
        self._updated_at = datetime.now(timezone.utc)

    def can_be_deleted(self) -> bool:
        """Check if strategy can be deleted"""
        return self._status in [StrategyStatus.DRAFT, StrategyStatus.STOPPED]

    def is_active(self) -> bool:
        """Check if strategy is active"""
        return self._status == StrategyStatus.ACTIVE

    def __str__(self) -> str:
        return f"Strategy({self._name}, {self._symbol}, {self._status})"
