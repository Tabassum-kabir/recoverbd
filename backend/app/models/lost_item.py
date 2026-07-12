# backend/app/models/lost_item.py
import enum
import uuid
from datetime import datetime
from sqlalchemy import Boolean, DateTime, Enum, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.models.base import BaseModel


class ItemCategory(str, enum.Enum):
    ELECTRONICS = "electronics"
    DOCUMENTS = "documents"
    WALLET_MONEY = "wallet_money"
    JEWELRY = "jewelry"
    CLOTHING = "clothing"
    BAGS = "bags"
    KEYS = "keys"
    MOBILE_PHONE = "mobile_phone"
    VEHICLE = "vehicle"
    PET = "pet"
    MEDICAL = "medical"
    OTHER = "other"


class ItemStatus(str, enum.Enum):
    ACTIVE = "active"
    MATCHED = "matched"
    CLAIMED = "claimed"
    RECOVERED = "recovered"
    CLOSED = "closed"
    EXPIRED = "expired"


class LostItem(BaseModel):
    __tablename__ = "lost_items"

    # Owner
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # Item Details
    title: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    category: Mapped[ItemCategory] = mapped_column(
        Enum(ItemCategory), nullable=False, index=True
    )
    subcategory: Mapped[str | None] = mapped_column(String(100), nullable=True)

    # Physical Attributes
    brand: Mapped[str | None] = mapped_column(String(100), nullable=True)
    model: Mapped[str | None] = mapped_column(String(100), nullable=True)
    color: Mapped[str | None] = mapped_column(String(50), nullable=True)
    size: Mapped[str | None] = mapped_column(String(50), nullable=True)
    serial_number: Mapped[str | None] = mapped_column(String(100), nullable=True)
    distinctive_features: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Loss Details
    lost_date: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True
    )
    lost_location: Mapped[str] = mapped_column(String(500), nullable=False)
    lost_division: Mapped[str | None] = mapped_column(String(100), nullable=True, index=True)
    lost_district: Mapped[str | None] = mapped_column(String(100), nullable=True, index=True)
    latitude: Mapped[float | None] = mapped_column(Numeric(10, 8), nullable=True)
    longitude: Mapped[float | None] = mapped_column(Numeric(11, 8), nullable=True)

    # Reward
    reward_offered: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    reward_amount: Mapped[float | None] = mapped_column(Numeric(10, 2), nullable=True)
    reward_currency: Mapped[str] = mapped_column(String(10), default="BDT", nullable=False)

    # Status
    status: Mapped[ItemStatus] = mapped_column(
        Enum(ItemStatus), default=ItemStatus.ACTIVE, nullable=False, index=True
    )
    is_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    view_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    # AI Fields
    text_embedding: Mapped[list | None] = mapped_column(JSONB, nullable=True)
    ai_tags: Mapped[dict | None] = mapped_column(JSONB, nullable=True)

    # Relationships
    user: Mapped["User"] = relationship("User", foreign_keys=[user_id])  # noqa: F821
    images: Mapped[list["Image"]] = relationship(  # noqa: F821
        "Image",
        primaryjoin="and_(Image.item_id == LostItem.id, Image.item_type == 'lost')",
        foreign_keys="Image.item_id",
        viewonly=True,
    )
    matches: Mapped[list["Match"]] = relationship(  # noqa: F821
        "Match", back_populates="lost_item", cascade="all, delete-orphan"
    )
