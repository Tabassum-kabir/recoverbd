# backend/app/core/dependencies.py
from typing import Annotated

from fastapi import Depends, Header
from jose import JWTError
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.core.security import decode_token
from app.core.exceptions import http_unauthorized, http_forbidden


# ─── Database Dependency ───────────────────────────────────────────────────────

DBSession = Annotated[AsyncSession, Depends(get_db)]


# ─── Token Extraction ──────────────────────────────────────────────────────────

async def get_current_token_payload(
    authorization: Annotated[str | None, Header()] = None,
) -> dict:
    """
    Extract and validate Bearer token from Authorization header.
    Returns the decoded JWT payload.
    """
    if not authorization or not authorization.startswith("Bearer "):
        raise http_unauthorized("Missing or invalid Authorization header")

    token = authorization.removeprefix("Bearer ").strip()

    try:
        payload = decode_token(token)
    except JWTError:
        raise http_unauthorized("Invalid or expired token")

    if payload.get("type") != "access":
        raise http_unauthorized("Invalid token type")

    return payload


TokenPayload = Annotated[dict, Depends(get_current_token_payload)]


# ─── Role Guards ───────────────────────────────────────────────────────────────

def require_role(*roles: str):
    """
    Dependency factory that enforces role-based access control.

    Usage:
        @router.get("/admin", dependencies=[Depends(require_role("admin"))])
    """
    async def role_checker(payload: TokenPayload) -> dict:
        user_role = payload.get("role", "")
        if user_role not in roles:
            raise http_forbidden(
                f"This action requires one of these roles: {', '.join(roles)}"
            )
        return payload
    return role_checker


def require_admin():
    return require_role("admin")


def require_organization():
    return require_role("admin", "organization")


def require_citizen():
    return require_role("admin", "organization", "citizen")
