
"""
Custom exceptions used throughout TeamFlow Planner.
"""


class AppError(Exception):
    """Base exception for application errors."""
    status = 400


class ValidationError(AppError):
    """Raised when input data is invalid."""
    status = 400


class NotFoundError(AppError):
    """Raised when a requested record does not exist."""
    status = 404


class ConflictError(AppError):
    """Raised when an operation conflicts with existing data."""
    status = 409
