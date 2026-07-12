# backend/app/schemas/match.py
import uuid
from datetime import datetime
from typing import Optional
from pydantic import BaseModel
from app.models.match import MatchStatus


class MatchItemSummary(BaseModel):
    """Minimal item info embedded in a match for list/detail views."""
    id: uuid.UUID
    title: str
    category: str
    brand: Optional[str] = None
    color: Optional[str] = None
    location: str
    date: Optional[datetime] = None
    image_url: Optional[str] = None
    status: str

    model_config = {"from_attributes": True}


class MatchResponse(BaseModel):
    id: uuid.UUID
    lost_item_id: uuid.UUID
    found_item_id: uuid.UUID
    confidence_score: float
    text_similarity: float
    image_similarity: float
    location_similarity: float
    date_similarity: float
    category_similarity: float
    attribute_similarity: float
    status: MatchStatus
    match_explanation: Optional[dict]
    ai_reasoning: Optional[str]
    is_auto_generated: bool
    created_at: datetime

    # Nested item summaries (populated by the router, not the ORM directly)
    lost_item: Optional[MatchItemSummary] = None
    found_item: Optional[MatchItemSummary] = None

    model_config = {"from_attributes": True}


class MatchWithItemsResponse(BaseModel):
    id: uuid.UUID
    confidence_score: float
    status: MatchStatus
    text_similarity: float
    image_similarity: float
    location_similarity: float
    date_similarity: float
    category_similarity: float
    attribute_similarity: float
    match_explanation: Optional[dict]
    ai_reasoning: Optional[str]
    created_at: datetime
    lost_item: Optional[MatchItemSummary] = None
    found_item: Optional[MatchItemSummary] = None

    model_config = {"from_attributes": True}


class MatchListResponse(BaseModel):
    matches: list[MatchResponse]
    total: int
