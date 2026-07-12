import uuid
from fastapi import APIRouter, Query, status
from app.core.dependencies import DBSession, TokenPayload
from app.core.exceptions import http_not_found
from app.services.notification_service import NotificationService
from app.schemas.notification import NotificationListResponse, NotificationResponse

router = APIRouter()


@router.get(
    "/",
    response_model=NotificationListResponse,
    summary="List my notifications",
)
async def list_notifications(
    payload: TokenPayload,
    db: DBSession,
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    unread_only: bool = Query(False),
):
    user_id = uuid.UUID(payload["sub"])
    service = NotificationService(db)
    return await service.get_user_notifications(user_id, skip, limit, unread_only)


@router.patch(
    "/{notification_id}/read",
    response_model=NotificationResponse,
    summary="Mark a notification as read",
)
async def mark_read(
    notification_id: uuid.UUID,
    payload: TokenPayload,
    db: DBSession,
):
    from app.core.exceptions import NotFoundException
    try:
        user_id = uuid.UUID(payload["sub"])
        service = NotificationService(db)
        return await service.mark_as_read(notification_id, user_id)
    except NotFoundException as e:
        raise http_not_found(e.message)


@router.patch(
    "/read-all",
    summary="Mark all notifications as read",
)
async def mark_all_read(
    payload: TokenPayload,
    db: DBSession,
):
    user_id = uuid.UUID(payload["sub"])
    service = NotificationService(db)
    return await service.mark_all_as_read(user_id)


@router.delete(
    "/{notification_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a notification",
)
async def delete_notification(
    notification_id: uuid.UUID,
    payload: TokenPayload,
    db: DBSession,
):
    from app.core.exceptions import NotFoundException
    try:
        user_id = uuid.UUID(payload["sub"])
        service = NotificationService(db)
        await service.delete_notification(notification_id, user_id)
    except NotFoundException as e:
        raise http_not_found(e.message)
