"""
Base exceptions for the application
"""
from typing import Any, Dict, Optional


class BaseAppException(Exception):
    """Base exception for all application errors"""

    def __init__(
        self,
        message: str,
        error_code: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
    ):
        self.message = message
        self.error_code = error_code or self.__class__.__name__
        self.details = details or {}
        super().__init__(self.message)

    def to_dict(self) -> Dict[str, Any]:
        """Convert exception to dictionary"""
        return {
            "error_code": self.error_code,
            "message": self.message,
            "details": self.details,
        }


class ValidationError(BaseAppException):
    """Validation error"""

    pass


class NotFoundError(BaseAppException):
    """Resource not found error"""

    pass


class ConflictError(BaseAppException):
    """Resource conflict error"""

    pass


class ExternalServiceError(BaseAppException):
    """External service error"""

    pass


class ExchangeError(ExternalServiceError):
    """Exchange API error"""

    pass


class DatabaseError(BaseAppException):
    """Database operation error"""

    pass


class ConfigurationError(BaseAppException):
    """Configuration error"""

    pass
