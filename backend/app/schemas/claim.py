# backend/app/schemas/claim.py
import uuid
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field
from app.models.claim import ClaimStatus


class ClaimCreateRequest(BaseModel):
    match_id: uuid.UUID
    description: str = Field(..., min_length=20, max_length=2000)
    proof_description: Optional[str] = Field(None, max_length=1000)
    contact_preference: str = Field("email", pattern="^(email|phone|both)$")


class ClaimReviewRequest(BaseModel):
    admin_notes: Optional[str] = Field(None, max_length=1000)


class ClaimRejectRequest(BaseModel):
    rejection_reason: str = Field(..., min_length=10, max_length=500)
    admin_notes: Optional[str] = Field(None, max_length=1000)


class ClaimResponse(BaseModel):
    id: uuid.UUID
    match_id: uuid.UUID
    claimant_id: uuid.UUID
    description: str
    proof_description: Optional[str]
    contact_preference: str
    status: ClaimStatus
    rejection_reason: Optional[str]
    admin_notes: Optional[str]
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ClaimListResponse(BaseModel):
    claims: list[ClaimResponse]
    total: int
    skip: int
    limit: int
