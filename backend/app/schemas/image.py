# backend/app/schemas/image.py
import uuid
from datetime import datetime
from typing import Optional
from pydantic import BaseModel


class ImageResponse(BaseModel):
    id: uuid.UUID
    item_id: uuid.UUID
    item_type: str
    url: str
    secure_url: str
    thumbnail_url: Optional[str]
    original_filename: Optional[str]
    file_size: Optional[int]
    width: Optional[int]
    height: Optional[int]
    format: Optional[str]
    is_primary: bool
    sort_order: int
    created_at: datetime

    model_config = {"from_attributes": True}


class ImageListResponse(BaseModel):
    images: list[ImageResponse]
    total: int
