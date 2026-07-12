# backend/app/schemas/notification.py
import uuid
from datetime import datetime
from typing import Optional
from pydantic import BaseModel
from app.models.notification import NotificationType, NotificationChannel

import uuid
from datetime import datetime
from typing import Optional
from pydantic import BaseModel
from app.models.notification import NotificationType, NotificationChannel
class NotificationResponse(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    type: NotificationType
    title: str
    message: str
    channel: NotificationChannel
    reference_id: Optional[uuid.UUID]
    reference_type: Optional[str]
    action_url: Optional[str]
    is_read: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class NotificationListResponse(BaseModel):
    notifications: list[NotificationResponse]
    total: int
    unread_count: int
class NotificationResponse(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    type: NotificationType
    title: str
    message: str
    channel: NotificationChannel
    reference_id: Optional[uuid.UUID]
    reference_type: Optional[str]
    action_url: Optional[str]
    is_read: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class NotificationListResponse(BaseModel):
    notifications: list[NotificationResponse]
    total: int
    unread_count: int


# ─── Internal (used only by NotificationService) ───────────────────────────────

class NotificationCreate(BaseModel):
    user_id: uuid.UUID
    type: NotificationType
    title: str
    message: str
    channel: NotificationChannel = NotificationChannel.IN_APP
    reference_id: Optional[uuid.UUID] = None
    reference_type: Optional[str] = None
    action_url: Optional[str] = None
    extra_data: Optional[dict] = None