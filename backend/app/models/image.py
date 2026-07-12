# backend/app/models/image.py
import enum
import uuid
from sqlalchemy import Boolean, Enum, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column
from app.models.base import BaseModel


class ImageType(str, enum.Enum):
    LOST = "lost"
    FOUND = "found"
    PROFILE = "profile"
    ORGANIZATION = "organization"
    DOCUMENT = "document"


class Image(BaseModel):
    __tablename__ = "images"

    # Owner reference (polymorphic by item_type)
    item_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), nullable=False, index=True
    )
    item_type: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    uploaded_by: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )

    # Cloudinary
    cloudinary_public_id: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    url: Mapped[str] = mapped_column(String(500), nullable=False)
    thumbnail_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    secure_url: Mapped[str] = mapped_column(String(500), nullable=False)

    # Metadata
    original_filename: Mapped[str | None] = mapped_column(String(255), nullable=True)
    file_size: Mapped[int | None] = mapped_column(Integer, nullable=True)
    width: Mapped[int | None] = mapped_column(Integer, nullable=True)
    height: Mapped[int | None] = mapped_column(Integer, nullable=True)
    format: Mapped[str | None] = mapped_column(String(10), nullable=True)
    is_primary: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    sort_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    # AI
    image_embedding: Mapped[list | None] = mapped_column(JSONB, nullable=True)
    ocr_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    ai_labels: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
