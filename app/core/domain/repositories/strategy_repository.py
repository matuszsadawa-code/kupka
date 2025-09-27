"""
Strategy repository interface
"""
from abc import ABC, abstractmethod
from typing import List, Optional

from ..entities.strategy import Strategy, StrategyStatus


class StrategyRepository(ABC):
    """
    Abstract repository for Strategy aggregate

    Defines the contract for strategy persistence operations.
    """

    @abstractmethod
    async def save(self, strategy: Strategy) -> Strategy:
        """
        Save strategy to persistence

        Args:
            strategy: Strategy entity to save

        Returns:
            Saved strategy with updated ID and timestamps
        """
        pass

    @abstractmethod
    async def get_by_id(self, strategy_id: int) -> Optional[Strategy]:
        """
        Get strategy by ID

        Args:
            strategy_id: Strategy ID

        Returns:
            Strategy entity or None if not found
        """
        pass

    @abstractmethod
    async def get_by_name(self, name: str) -> Optional[Strategy]:
        """
        Get strategy by name

        Args:
            name: Strategy name

        Returns:
            Strategy entity or None if not found
        """
        pass

    @abstractmethod
    async def get_all(
        self,
        status: Optional[StrategyStatus] = None,
        symbol: Optional[str] = None,
        limit: Optional[int] = None,
        offset: Optional[int] = None,
    ) -> List[Strategy]:
        """
        Get all strategies with optional filters

        Args:
            status: Filter by status
            symbol: Filter by symbol
            limit: Maximum number of results
            offset: Number of results to skip

        Returns:
            List of strategy entities
        """
        pass

    @abstractmethod
    async def delete(self, strategy_id: int) -> bool:
        """
        Delete strategy by ID

        Args:
            strategy_id: Strategy ID

        Returns:
            True if deleted, False if not found
        """
        pass
