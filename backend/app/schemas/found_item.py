# backend/app/schemas/found_item.py
import uuid
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field
from app.models.lost_item import ItemCategory
from app.models.found_item import FoundItemStatus


class FoundItemCreateRequest(BaseModel):
    title: str = Field(..., min_length=3, max_length=255)
    description: str = Field(..., min_length=10)
    category: ItemCategory
    subcategory: Optional[str] = None
    brand: Optional[str] = None
    model: Optional[str] = None
    color: Optional[str] = None
    size: Optional[str] = None
    distinctive_features: Optional[str] = None
    found_date: datetime
    found_location: str = Field(..., min_length=3)
    found_division: Optional[str] = None
    found_district: Optional[str] = None
    latitude: Optional[float] = Field(None, ge=-90, le=90)
    longitude: Optional[float] = Field(None, ge=-180, le=180)
    storage_location: Optional[str] = None
    storage_until: Optional[datetime] = None
    organization_id: Optional[uuid.UUID] = None


class FoundItemUpdateRequest(BaseModel):
    title: Optional[str] = Field(None, min_length=3, max_length=255)
    description: Optional[str] = Field(None, min_length=10)
    category: Optional[ItemCategory] = None
    subcategory: Optional[str] = None
    brand: Optional[str] = None
    model: Optional[str] = None
    color: Optional[str] = None
    distinctive_features: Optional[str] = None
    found_date: Optional[datetime] = None
    found_location: Optional[str] = None
    found_division: Optional[str] = None
    found_district: Optional[str] = None
    latitude: Optional[float] = Field(None, ge=-90, le=90)
    longitude: Optional[float] = Field(None, ge=-180, le=180)
    storage_location: Optional[str] = None
    storage_until: Optional[datetime] = None
    status: Optional[FoundItemStatus] = None


class FoundItemResponse(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    organization_id: Optional[uuid.UUID]
    title: str
    description: str
    category: ItemCategory
    subcategory: Optional[str]
    brand: Optional[str]
    model: Optional[str]
    color: Optional[str]
    size: Optional[str]
    distinctive_features: Optional[str]
    found_date: datetime
    found_location: str
    found_division: Optional[str]
    found_district: Optional[str]
    latitude: Optional[float]
    longitude: Optional[float]
    storage_location: Optional[str]
    storage_until: Optional[datetime]
    status: FoundItemStatus
    is_verified: bool
    view_count: int
    ocr_extracted_text: Optional[str]
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class FoundItemListResponse(BaseModel):
    items: list[FoundItemResponse]
    total: int
    skip: int
    limit: int
