# backend/app/models/match.py
import enum
import uuid
from sqlalchemy import Enum, ForeignKey, Numeric, String, Text
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.models.base import BaseModel


class MatchStatus(str, enum.Enum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    REJECTED = "rejected"
    EXPIRED = "expired"


class Match(BaseModel):
    __tablename__ = "matches"

    # References
    lost_item_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("lost_items.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    found_item_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("found_items.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # Confidence Scores (weighted components)
    confidence_score: Mapped[float] = mapped_column(
        Numeric(5, 4), nullable=False, index=True
    )
    text_similarity: Mapped[float] = mapped_column(Numeric(5, 4), default=0.0, nullable=False)
    image_similarity: Mapped[float] = mapped_column(Numeric(5, 4), default=0.0, nullable=False)
    location_similarity: Mapped[float] = mapped_column(Numeric(5, 4), default=0.0, nullable=False)
    date_similarity: Mapped[float] = mapped_column(Numeric(5, 4), default=0.0, nullable=False)
    category_similarity: Mapped[float] = mapped_column(Numeric(5, 4), default=0.0, nullable=False)
    attribute_similarity: Mapped[float] = mapped_column(Numeric(5, 4), default=0.0, nullable=False)

    # Match Metadata
    status: Mapped[MatchStatus] = mapped_column(
        Enum(MatchStatus), default=MatchStatus.PENDING, nullable=False, index=True
    )
    match_explanation: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    ai_reasoning: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_auto_generated: Mapped[bool] = mapped_column(default=True, nullable=False)
    reviewed_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)

    # Relationships
    lost_item: Mapped["LostItem"] = relationship(  # noqa: F821
        "LostItem", back_populates="matches"
    )
    found_item: Mapped["FoundItem"] = relationship(  # noqa: F821
        "FoundItem", back_populates="matches"
    )
    claims: Mapped[list["Claim"]] = relationship(  # noqa: F821
        "Claim", back_populates="match", cascade="all, delete-orphan"
    )
