# backend/app/core/exceptions.py
from fastapi import HTTPException, status


class RecoverBDException(Exception):
    """Base exception for all RecoverBD application errors."""
    def __init__(self, message: str):
        self.message = message
        super().__init__(message)


class NotFoundException(RecoverBDException):
    """Raised when a requested resource is not found."""
    pass


class UnauthorizedException(RecoverBDException):
    """Raised when authentication fails."""
    pass


class ForbiddenException(RecoverBDException):
    """Raised when user lacks permission for an action."""
    pass


class ConflictException(RecoverBDException):
    """Raised when a resource conflict occurs (e.g., duplicate email)."""
    pass


class ValidationException(RecoverBDException):
    """Raised when business validation fails."""
    pass


# ─── HTTP Exception Factories ──────────────────────────────────────────────────

def http_not_found(detail: str = "Resource not found") -> HTTPException:
    return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=detail)


def http_unauthorized(detail: str = "Authentication required") -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=detail,
        headers={"WWW-Authenticate": "Bearer"},
    )


def http_forbidden(detail: str = "Insufficient permissions") -> HTTPException:
    return HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=detail)


def http_conflict(detail: str = "Resource already exists") -> HTTPException:
    return HTTPException(status_code=status.HTTP_409_CONFLICT, detail=detail)


def http_bad_request(detail: str = "Bad request") -> HTTPException:
    return HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=detail)


def http_unprocessable(detail: str = "Validation error") -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        detail=detail,
    )
