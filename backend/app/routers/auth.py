# backend/app/routers/auth.py
import uuid
from fastapi import APIRouter, status, Depends
from loguru import logger

from app.core.dependencies import DBSession, TokenPayload
from app.core.exceptions import (
    http_conflict,
    http_unauthorized,
    http_forbidden,
    http_not_found,
    http_bad_request,
)
from app.services.auth_service import AuthService
from app.schemas.user import (
    UserRegisterRequest,
    UserLoginRequest,
    RefreshTokenRequest,
    ChangePasswordRequest,
    UpdateProfileRequest,
    TokenResponse,
    UserPrivateResponse,
    MessageResponse,
)
from app.config import settings

router = APIRouter()


def _build_token_response(user, access_token: str, refresh_token: str) -> TokenResponse:
    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        token_type="bearer",
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user=UserPrivateResponse.model_validate(user),
    )


@router.post(
    "/register",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user",
)
async def register(data: UserRegisterRequest, db: DBSession):
    """
    Register a new citizen, organization, or admin account.
    Returns JWT access and refresh tokens on success.
    """
    from app.core.exceptions import ConflictException
    try:
        service = AuthService(db)
        user, access_token, refresh_token = await service.register(data)
        return _build_token_response(user, access_token, refresh_token)
    except ConflictException as e:
        raise http_conflict(e.message)


@router.post(
    "/login",
    response_model=TokenResponse,
    status_code=status.HTTP_200_OK,
    summary="Login with email and password",
)
async def login(data: UserLoginRequest, db: DBSession):
    """
    Authenticate with email and password.
    Returns JWT access and refresh tokens.
    """
    from app.core.exceptions import UnauthorizedException, ForbiddenException
    try:
        service = AuthService(db)
        user, access_token, refresh_token = await service.login(data)
        return _build_token_response(user, access_token, refresh_token)
    except UnauthorizedException as e:
        raise http_unauthorized(e.message)
    except ForbiddenException as e:
        raise http_forbidden(e.message)


@router.post(
    "/refresh",
    response_model=TokenResponse,
    status_code=status.HTTP_200_OK,
    summary="Refresh access token",
)
async def refresh_token(data: RefreshTokenRequest, db: DBSession):
    """
    Exchange a valid refresh token for a new access + refresh token pair.
    Old refresh token is invalidated (rotation).
    """
    from app.core.exceptions import UnauthorizedException
    try:
        service = AuthService(db)
        user, access_token, refresh_token = await service.refresh_tokens(data.refresh_token)
        return _build_token_response(user, access_token, refresh_token)
    except UnauthorizedException as e:
        raise http_unauthorized(e.message)


@router.post(
    "/logout",
    response_model=MessageResponse,
    status_code=status.HTTP_200_OK,
    summary="Logout current user",
)
async def logout(payload: TokenPayload, db: DBSession):
    """
    Revoke the current user's refresh token.
    Client must discard the access token locally.
    """
    user_id = uuid.UUID(payload["sub"])
    service = AuthService(db)
    await service.logout(user_id)
    return MessageResponse(message="Logged out successfully")


@router.get(
    "/me",
    response_model=UserPrivateResponse,
    status_code=status.HTTP_200_OK,
    summary="Get current user profile",
)
async def get_me(payload: TokenPayload, db: DBSession):
    """Return the authenticated user's full profile."""
    from app.core.exceptions import NotFoundException
    try:
        user_id = uuid.UUID(payload["sub"])
        service = AuthService(db)
        user = await service.get_current_user(user_id)
        return UserPrivateResponse.model_validate(user)
    except NotFoundException as e:
        raise http_not_found(e.message)


@router.patch(
    "/me",
    response_model=UserPrivateResponse,
    status_code=status.HTTP_200_OK,
    summary="Update current user profile",
)
async def update_profile(
    data: UpdateProfileRequest, payload: TokenPayload, db: DBSession
):
    """Update the authenticated user's profile fields."""
    from app.core.exceptions import NotFoundException, ValidationException
    try:
        user_id = uuid.UUID(payload["sub"])
        service = AuthService(db)
        user = await service.update_profile(user_id, data)
        return UserPrivateResponse.model_validate(user)
    except NotFoundException as e:
        raise http_not_found(e.message)
    except ValidationException as e:
        raise http_bad_request(e.message)


@router.post(
    "/change-password",
    response_model=MessageResponse,
    status_code=status.HTTP_200_OK,
    summary="Change password",
)
async def change_password(
    data: ChangePasswordRequest, payload: TokenPayload, db: DBSession
):
    """Change the authenticated user's password. Invalidates all sessions."""
    from app.core.exceptions import (
        UnauthorizedException, NotFoundException, ValidationException
    )
    try:
        user_id = uuid.UUID(payload["sub"])
        service = AuthService(db)
        await service.change_password(user_id, data)
        return MessageResponse(message="Password changed successfully. Please log in again.")
    except UnauthorizedException as e:
        raise http_unauthorized(e.message)
    except NotFoundException as e:
        raise http_not_found(e.message)
    except ValidationException as e:
        raise http_bad_request(e.message)
