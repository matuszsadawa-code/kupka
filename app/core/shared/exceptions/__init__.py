"""
Shared exceptions for the application
"""
from .base import (
    BaseAppException,
    ConfigurationError,
    ConflictError,
    DatabaseError,
    ExchangeError,
    ExternalServiceError,
    NotFoundError,
    ValidationError,
)

__all__ = [
    "BaseAppException",
    "ValidationError",
    "NotFoundError",
    "ConflictError",
    "ExternalServiceError",
    "ExchangeError",
    "DatabaseError",
    "ConfigurationError",
]
