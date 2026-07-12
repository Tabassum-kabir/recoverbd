# backend/app/models/found_item.py
import enum
import uuid
from datetime import datetime
from sqlalchemy import Boolean, DateTime, Enum, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.models.base import BaseModel
from app.models.lost_item import ItemCategory, ItemStatus


class FoundItemStatus(str, enum.Enum):
    AVAILABLE = "available"
    MATCHED = "matched"
    CLAIMED = "claimed"
    RETURNED = "returned"
    CLOSED = "closed"


class FoundItem(BaseModel):
    __tablename__ = "found_items"

    # Finder
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    organization_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="SET NULL"),
        nullable=True,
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
    distinctive_features: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Found Details
    found_date: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True
    )
    found_location: Mapped[str] = mapped_column(String(500), nullable=False)
    found_division: Mapped[str | None] = mapped_column(String(100), nullable=True, index=True)
    found_district: Mapped[str | None] = mapped_column(String(100), nullable=True, index=True)
    latitude: Mapped[float | None] = mapped_column(Numeric(10, 8), nullable=True)
    longitude: Mapped[float | None] = mapped_column(Numeric(11, 8), nullable=True)

    # Storage
    storage_location: Mapped[str | None] = mapped_column(String(500), nullable=True)
    storage_until: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    # Status
    status: Mapped[FoundItemStatus] = mapped_column(
        Enum(FoundItemStatus), default=FoundItemStatus.AVAILABLE, nullable=False, index=True
    )
    is_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    view_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    # AI Fields
    text_embedding: Mapped[list | None] = mapped_column(JSONB, nullable=True)
    ai_tags: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    ocr_extracted_text: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Relationships
    user: Mapped["User"] = relationship("User", foreign_keys=[user_id])  # noqa: F821
    organization: Mapped["Organization"] = relationship(  # noqa: F821
        "Organization", foreign_keys=[organization_id]
    )
    images: Mapped[list["Image"]] = relationship(  # noqa: F821
        "Image",
        primaryjoin="and_(Image.item_id == FoundItem.id, Image.item_type == 'found')",
        foreign_keys="Image.item_id",
        viewonly=True,
    )
    matches: Mapped[list["Match"]] = relationship(  # noqa: F821
        "Match", back_populates="found_item", cascade="all, delete-orphan"
    )
