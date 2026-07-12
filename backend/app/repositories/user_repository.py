# backend/app/repositories/user_repository.py
import uuid
from typing import Optional

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User, UserRole, UserStatus


class UserRepository:
    """
    Handles all database operations for the User model.
    No business logic here - only raw DB queries.
    """

    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(self, **kwargs) -> User:
        """Create and persist a new user."""
        user = User(**kwargs)
        self.db.add(user)
        await self.db.flush()  # get ID without committing
        await self.db.refresh(user)
        return user

    async def get_by_id(self, user_id: uuid.UUID) -> Optional[User]:
        """Fetch user by UUID primary key."""
        result = await self.db.execute(
            select(User).where(User.id == user_id)
        )
        return result.scalar_one_or_none()

    async def get_by_email(self, email: str) -> Optional[User]:
        """Fetch user by email address (case-insensitive)."""
        result = await self.db.execute(
            select(User).where(User.email == email.lower().strip())
        )
        return result.scalar_one_or_none()

    async def get_by_phone(self, phone: str) -> Optional[User]:
        """Fetch user by phone number."""
        result = await self.db.execute(
            select(User).where(User.phone == phone)
        )
        return result.scalar_one_or_none()

    async def email_exists(self, email: str) -> bool:
        """Check if an email is already registered."""
        result = await self.db.execute(
            select(User.id).where(User.email == email.lower().strip())
        )
        return result.scalar_one_or_none() is not None

    async def phone_exists(self, phone: str) -> bool:
        """Check if a phone number is already registered."""
        result = await self.db.execute(
            select(User.id).where(User.phone == phone)
        )
        return result.scalar_one_or_none() is not None

    async def update_refresh_token(
        self, user_id: uuid.UUID, refresh_token: Optional[str]
    ) -> None:
        """Store or clear the refresh token for a user."""
        await self.db.execute(
            update(User)
            .where(User.id == user_id)
            .values(refresh_token=refresh_token)
        )
        await self.db.flush()

    async def increment_failed_login(self, user_id: uuid.UUID) -> int:
        """Increment failed login counter and return new count."""
        user = await self.get_by_id(user_id)
        if user:
            user.failed_login_attempts += 1
            if user.failed_login_attempts >= 5:
                user.is_locked = True
            await self.db.flush()
            return user.failed_login_attempts
        return 0

    async def reset_failed_login(self, user_id: uuid.UUID) -> None:
        """Reset failed login counter after successful login."""
        await self.db.execute(
            update(User)
            .where(User.id == user_id)
            .values(failed_login_attempts=0, is_locked=False)
        )

    async def update_profile(self, user_id: uuid.UUID, **kwargs) -> Optional[User]:
        """Update user profile fields."""
        await self.db.execute(
            update(User).where(User.id == user_id).values(**kwargs)
        )
        return await self.get_by_id(user_id)

    async def update_password(
        self, user_id: uuid.UUID, hashed_password: str
    ) -> None:
        """Update user's hashed password."""
        await self.db.execute(
            update(User)
            .where(User.id == user_id)
            .values(hashed_password=hashed_password)
        )

    async def list_all(
        self,
        skip: int = 0,
        limit: int = 20,
        role: Optional[UserRole] = None,
        status: Optional[UserStatus] = None,
    ) -> list[User]:
        """List users with optional filters (admin use)."""
        query = select(User)
        if role:
            query = query.where(User.role == role)
        if status:
            query = query.where(User.status == status)
        query = query.offset(skip).limit(limit).order_by(User.created_at.desc())
        result = await self.db.execute(query)
        return list(result.scalars().all())

    async def count_all(self) -> int:
        """Count total registered users."""
        from sqlalchemy import func
        result = await self.db.execute(select(func.count(User.id)))
        return result.scalar_one()
