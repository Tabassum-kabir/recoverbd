# backend/app/models/claim.py
import enum
import uuid
from sqlalchemy import Enum, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.models.base import BaseModel


class ClaimStatus(str, enum.Enum):
    SUBMITTED = "submitted"
    UNDER_REVIEW = "under_review"
    APPROVED = "approved"
    REJECTED = "rejected"
    WITHDRAWN = "withdrawn"


class Claim(BaseModel):
    __tablename__ = "claims"

    # References
    match_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("matches.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    claimant_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    reviewed_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    # Claim Details
    description: Mapped[str] = mapped_column(Text, nullable=False)
    proof_description: Mapped[str | None] = mapped_column(Text, nullable=True)
    proof_documents: Mapped[list | None] = mapped_column(JSONB, nullable=True)
    contact_preference: Mapped[str] = mapped_column(
        String(20), default="email", nullable=False
    )

    # Status
    status: Mapped[ClaimStatus] = mapped_column(
        Enum(ClaimStatus), default=ClaimStatus.SUBMITTED, nullable=False, index=True
    )
    rejection_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    admin_notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Relationships
    match: Mapped["Match"] = relationship("Match", back_populates="claims")  # noqa: F821
    claimant: Mapped["User"] = relationship(  # noqa: F821
        "User", foreign_keys=[claimant_id]
    )
    reviewer: Mapped["User"] = relationship(  # noqa: F821
        "User", foreign_keys=[reviewed_by]
    )
