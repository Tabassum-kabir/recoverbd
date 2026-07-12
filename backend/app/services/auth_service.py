# backend/app/services/auth_service.py
import uuid
from typing import Optional
from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User, UserStatus
from app.repositories.user_repository import UserRepository
from app.core.security import (
    hash_password,
    verify_password,
    create_access_token,
    create_refresh_token,
    decode_token,
)
from app.core.exceptions import (
    ConflictException,
    UnauthorizedException,
    NotFoundException,
    ForbiddenException,
    ValidationException,
)
from app.schemas.user import (
    UserRegisterRequest,
    UserLoginRequest,
    UpdateProfileRequest,
    ChangePasswordRequest,
)
from app.config import settings


class AuthService:
    """
    Handles all authentication and user management business logic.
    Calls UserRepository for DB operations.
    """

    def __init__(self, db: AsyncSession):
        self.db = db
        self.repo = UserRepository(db)

    async def register(self, data: UserRegisterRequest) -> tuple[User, str, str]:
        """
        Register a new user.

        Returns:
            Tuple of (user, access_token, refresh_token)

        Raises:
            ConflictException: If email or phone already exists.
        """
        # Normalize email
        email = data.email.lower().strip()

        # Check for duplicate email
        if await self.repo.email_exists(email):
            raise ConflictException(f"Email '{email}' is already registered")

        # Check for duplicate phone
        if data.phone and await self.repo.phone_exists(data.phone):
            raise ConflictException(f"Phone '{data.phone}' is already registered")

        # Create user
        user = await self.repo.create(
            email=email,
            full_name=data.full_name.strip(),
            hashed_password=hash_password(data.password),
            phone=data.phone,
            role=data.role,
            division=data.division,
            district=data.district,
            status=UserStatus.ACTIVE,
        )

        # Generate tokens
        access_token = create_access_token(
            subject=user.id,
            extra_claims={"role": user.role.value, "email": user.email},
        )
        refresh_token = create_refresh_token(subject=user.id)

        # Persist refresh token
        await self.repo.update_refresh_token(user.id, refresh_token)

        logger.info(f"New user registered: {user.email} [{user.role}]")
        return user, access_token, refresh_token

    async def login(self, data: UserLoginRequest) -> tuple[User, str, str]:
        """
        Authenticate a user with email and password.

        Returns:
            Tuple of (user, access_token, refresh_token)

        Raises:
            UnauthorizedException: If credentials are invalid.
            ForbiddenException: If account is locked or suspended.
        """
        email = data.email.lower().strip()
        user = await self.repo.get_by_email(email)

        # Generic error to prevent email enumeration
        if not user:
            raise UnauthorizedException("Invalid email or password")

        # Check account status
        if user.is_locked:
            raise ForbiddenException(
                "Account is locked due to too many failed login attempts. "
                "Please contact support."
            )

        if user.status == UserStatus.SUSPENDED:
            raise ForbiddenException("Account has been suspended. Please contact support.")

        if user.status == UserStatus.INACTIVE:
            raise ForbiddenException("Account is inactive.")

        # Verify password
        if not verify_password(data.password, user.hashed_password):
            await self.repo.increment_failed_login(user.id)
            raise UnauthorizedException("Invalid email or password")

        # Reset failed attempts on success
        await self.repo.reset_failed_login(user.id)

        # Generate new tokens
        access_token = create_access_token(
            subject=user.id,
            extra_claims={"role": user.role.value, "email": user.email},
        )
        refresh_token = create_refresh_token(subject=user.id)

        # Persist refresh token
        await self.repo.update_refresh_token(user.id, refresh_token)

        logger.info(f"User logged in: {user.email}")
        return user, access_token, refresh_token

    async def refresh_tokens(self, refresh_token: str) -> tuple[User, str, str]:
        """
        Issue new access + refresh tokens using a valid refresh token.

        Raises:
            UnauthorizedException: If token is invalid or revoked.
        """
        from jose import JWTError

        try:
            payload = decode_token(refresh_token)
        except JWTError:
            raise UnauthorizedException("Invalid or expired refresh token")

        if payload.get("type") != "refresh":
            raise UnauthorizedException("Invalid token type")

        user_id = payload.get("sub")
        if not user_id:
            raise UnauthorizedException("Invalid token payload")

        user = await self.repo.get_by_id(uuid.UUID(user_id))
        if not user:
            raise UnauthorizedException("User not found")

        # Verify stored refresh token matches (rotation check)
        if user.refresh_token != refresh_token:
            raise UnauthorizedException("Refresh token has been revoked")

        # Issue new token pair
        new_access = create_access_token(
            subject=user.id,
            extra_claims={"role": user.role.value, "email": user.email},
        )
        new_refresh = create_refresh_token(subject=user.id)
        await self.repo.update_refresh_token(user.id, new_refresh)

        logger.info(f"Tokens refreshed for user: {user.email}")
        return user, new_access, new_refresh

    async def logout(self, user_id: uuid.UUID) -> None:
        """Revoke refresh token on logout."""
        await self.repo.update_refresh_token(user_id, None)
        logger.info(f"User logged out: {user_id}")

    async def get_current_user(self, user_id: uuid.UUID) -> User:
        """Fetch the currently authenticated user."""
        user = await self.repo.get_by_id(user_id)
        if not user:
            raise NotFoundException("User not found")
        return user

    async def change_password(
        self, user_id: uuid.UUID, data: ChangePasswordRequest
    ) -> None:
        """Change user password after verifying current password."""
        user = await self.repo.get_by_id(user_id)
        if not user:
            raise NotFoundException("User not found")

        if not verify_password(data.current_password, user.hashed_password):
            raise UnauthorizedException("Current password is incorrect")

        if data.current_password == data.new_password:
            raise ValidationException("New password must differ from current password")

        await self.repo.update_password(user_id, hash_password(data.new_password))
        # Revoke all sessions
        await self.repo.update_refresh_token(user_id, None)
        logger.info(f"Password changed for user: {user_id}")

    async def update_profile(
        self, user_id: uuid.UUID, data: UpdateProfileRequest
    ) -> User:
        """Update user profile fields."""
        update_data = data.model_dump(exclude_none=True)
        if not update_data:
            raise ValidationException("No fields provided to update")

        user = await self.repo.update_profile(user_id, **update_data)
        if not user:
            raise NotFoundException("User not found")
        return user
