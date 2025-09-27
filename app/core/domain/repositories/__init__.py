"""
Domain repositories module

This module contains repository interfaces that define contracts
for data persistence operations in the domain layer.
"""

from .strategy_repository import StrategyRepository

__all__ = ["StrategyRepository"]
