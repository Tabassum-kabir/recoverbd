# backend/app/schemas/user.py
import uuid
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, EmailStr, Field, field_validator
from app.models.user import UserRole, UserStatus


# ─── Request Schemas ───────────────────────────────────────────────────────────

class UserRegisterRequest(BaseModel):
    email: EmailStr
    full_name: str = Field(..., min_length=2, max_length=255)
    password: str = Field(..., min_length=8, max_length=128)
    phone: Optional[str] = Field(None, pattern=r"^\+?[0-9]{10,15}$")
    role: UserRole = UserRole.CITIZEN
    division: Optional[str] = None
    district: Optional[str] = None

    @field_validator("password")
    @classmethod
    def validate_password_strength(cls, v: str) -> str:
        if not any(c.isupper() for c in v):
            raise ValueError("Password must contain at least one uppercase letter")
        if not any(c.isdigit() for c in v):
            raise ValueError("Password must contain at least one digit")
        return v

    @field_validator("full_name")
    @classmethod
    def validate_full_name(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("Full name cannot be blank")
        return v.strip()


class UserLoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=1)


class RefreshTokenRequest(BaseModel):
    refresh_token: str


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str = Field(..., min_length=8, max_length=128)

    @field_validator("new_password")
    @classmethod
    def validate_new_password(cls, v: str) -> str:
        if not any(c.isupper() for c in v):
            raise ValueError("Password must contain at least one uppercase letter")
        if not any(c.isdigit() for c in v):
            raise ValueError("Password must contain at least one digit")
        return v


class UpdateProfileRequest(BaseModel):
    full_name: Optional[str] = Field(None, min_length=2, max_length=255)
    phone: Optional[str] = Field(None, pattern=r"^\+?[0-9]{10,15}$")
    bio: Optional[str] = Field(None, max_length=500)
    address: Optional[str] = Field(None, max_length=500)
    division: Optional[str] = None
    district: Optional[str] = None


# ─── Response Schemas ──────────────────────────────────────────────────────────

class UserPublicResponse(BaseModel):
    id: uuid.UUID
    full_name: str
    role: UserRole
    avatar_url: Optional[str]
    division: Optional[str]
    district: Optional[str]
    created_at: datetime

    model_config = {"from_attributes": True}


class UserPrivateResponse(BaseModel):
    id: uuid.UUID
    email: str
    phone: Optional[str]
    full_name: str
    role: UserRole
    status: UserStatus
    avatar_url: Optional[str]
    bio: Optional[str]
    address: Optional[str]
    division: Optional[str]
    district: Optional[str]
    is_email_verified: bool
    is_phone_verified: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int  # seconds
    user: UserPrivateResponse


class MessageResponse(BaseModel):
    message: str
    success: bool = True
