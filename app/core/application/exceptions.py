"""Application-specific exceptions"""

from typing import Dict, Any, Optional


class ApplicationError(Exception):
    """Base exception for application errors"""

    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(message)
        self.message = message
        self.details = details or {}


class StrategyNotFoundError(ApplicationError):
    """Raised when strategy is not found"""

    def __init__(self, strategy_id: str):
        message = f"Strategy with ID {strategy_id} not found"
        super().__init__(message)
        self.strategy_id = strategy_id


class StrategyValidationError(ApplicationError):
    """Raised when strategy validation fails"""

    def __init__(self, message: str, validation_errors: Optional[Dict[str, Any]] = None):
        super().__init__(message)
        self.validation_errors = validation_errors or {}


class StrategyStateError(ApplicationError):
    """Raised when strategy is in invalid state for operation"""

    def __init__(self, message: str, current_state: str, required_state: Optional[str] = None):
        super().__init__(message)
        self.current_state = current_state
        self.required_state = required_state


class GridCalculationError(ApplicationError):
    """Raised when grid calculation fails"""

    def __init__(self, message: str, parameters: Optional[Dict[str, Any]] = None):
        super().__init__(message)
        self.parameters = parameters or {}


class InsufficientCapitalError(ApplicationError):
    """Raised when there's insufficient capital for strategy"""

    def __init__(self, required: float, available: float):
        message = f"Insufficient capital: required {required}, available {available}"
        super().__init__(message)
        self.required = required
        self.available = available


class ExchangeConnectionError(ApplicationError):
    """Raised when exchange connection fails"""

    def __init__(self, message: str, exchange: Optional[str] = None):
        super().__init__(message)
        self.exchange = exchange


class OrderExecutionError(ApplicationError):
    """Raised when order execution fails"""

    def __init__(self, message: str, order_id: Optional[str] = None, exchange_error: Optional[str] = None):
        super().__init__(message)
        self.order_id = order_id
        self.exchange_error = exchange_error


class RiskLimitExceededError(ApplicationError):
    """Raised when risk limits are exceeded"""

    def __init__(
        self, message: str, limit_type: str, current_value: float, limit_value: float
    ):
        super().__init__(message)
        self.limit_type = limit_type
        self.current_value = current_value
        self.limit_value = limit_value
