# backend/app/schemas/lost_item.py
import uuid
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field
from app.models.lost_item import ItemCategory, ItemStatus


class LostItemCreateRequest(BaseModel):
    title: str = Field(..., min_length=3, max_length=255)
    description: str = Field(..., min_length=10)
    category: ItemCategory
    subcategory: Optional[str] = None
    brand: Optional[str] = None
    model: Optional[str] = None
    color: Optional[str] = None
    size: Optional[str] = None
    serial_number: Optional[str] = None
    distinctive_features: Optional[str] = None
    lost_date: datetime
    lost_location: str = Field(..., min_length=3)
    lost_division: Optional[str] = None
    lost_district: Optional[str] = None
    latitude: Optional[float] = Field(None, ge=-90, le=90)
    longitude: Optional[float] = Field(None, ge=-180, le=180)
    reward_offered: bool = False
    reward_amount: Optional[float] = Field(None, ge=0)
    reward_currency: str = "BDT"


class LostItemUpdateRequest(BaseModel):
    title: Optional[str] = Field(None, min_length=3, max_length=255)
    description: Optional[str] = Field(None, min_length=10)
    category: Optional[ItemCategory] = None
    subcategory: Optional[str] = None
    brand: Optional[str] = None
    model: Optional[str] = None
    color: Optional[str] = None
    size: Optional[str] = None
    distinctive_features: Optional[str] = None
    lost_date: Optional[datetime] = None
    lost_location: Optional[str] = None
    lost_division: Optional[str] = None
    lost_district: Optional[str] = None
    latitude: Optional[float] = Field(None, ge=-90, le=90)
    longitude: Optional[float] = Field(None, ge=-180, le=180)
    reward_offered: Optional[bool] = None
    reward_amount: Optional[float] = Field(None, ge=0)
    status: Optional[ItemStatus] = None


class LostItemResponse(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    title: str
    description: str
    category: ItemCategory
    subcategory: Optional[str]
    brand: Optional[str]
    model: Optional[str]
    color: Optional[str]
    size: Optional[str]
    serial_number: Optional[str]
    distinctive_features: Optional[str]
    lost_date: datetime
    lost_location: str
    lost_division: Optional[str]
    lost_district: Optional[str]
    latitude: Optional[float]
    longitude: Optional[float]
    reward_offered: bool
    reward_amount: Optional[float]
    reward_currency: str
    status: ItemStatus
    is_verified: bool
    view_count: int
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class LostItemListResponse(BaseModel):
    items: list[LostItemResponse]
    total: int
    skip: int
    limit: int
