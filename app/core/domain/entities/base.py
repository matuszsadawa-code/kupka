"""
Base domain entities for the Grid Futures Trader application.
"""
from abc import ABC
from datetime import datetime
from typing import Any, Dict, List, Optional


class Entity(ABC):
    """Base entity class"""

    def __init__(self, id: Optional[int] = None):
        self._id = id

    @property
    def id(self) -> Optional[int]:
        return self._id

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Entity):
            return False
        return self._id == other._id

    def __hash__(self) -> int:
        return hash(self._id)


class AggregateRoot(Entity):
    """Base aggregate root class"""

    def __init__(self, id: Optional[int] = None):
        super().__init__(id)
        self._domain_events: List[Any] = []

    def add_domain_event(self, event: Any) -> None:
        """Add domain event to be published"""
        self._domain_events.append(event)

    def clear_domain_events(self) -> None:
        """Clear domain events after publishing"""
        self._domain_events.clear()

    @property
    def domain_events(self) -> List[Any]:
        """Get domain events"""
        return self._domain_events.copy()


class ValueObject(ABC):
    """Base value object class"""

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, self.__class__):
            return False
        return self.__dict__ == other.__dict__

    def __hash__(self) -> int:
        return hash(tuple(sorted(self.__dict__.items())))
