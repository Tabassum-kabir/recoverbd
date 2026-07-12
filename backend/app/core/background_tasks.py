import uuid
from typing import Optional
from fastapi import BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from loguru import logger
from app.models.notification import NotificationType


def trigger_match_notification(
    background_tasks: BackgroundTasks,
    db: AsyncSession,
    user_id: uuid.UUID,
    item_name: str,
    confidence: float,
    match_id: uuid.UUID,
    base_url: str = "http://localhost:3000",
) -> None:
    async def _task():
        try:
            from app.services.notification_service import NotificationService
            await NotificationService(db).notify_match_found(
                user_id=user_id,
                item_name=item_name,
                confidence=confidence,
                match_id=match_id,
                base_url=base_url,
            )
        except Exception as e:
            logger.error(f"[BG] match notification failed: {e}")

    background_tasks.add_task(_task)


def trigger_claim_notification(
    background_tasks: BackgroundTasks,
    db: AsyncSession,
    user_id: uuid.UUID,
    notification_type: NotificationType,
    item_name: str,
    claim_id: uuid.UUID,
    base_url: str = "http://localhost:3000",
    reason: Optional[str] = None,
) -> None:
    async def _task():
        try:
            from app.services.notification_service import NotificationService
            svc = NotificationService(db)
            if notification_type == NotificationType.CLAIM_SUBMITTED:
                await svc.notify_claim_submitted(user_id, item_name, claim_id, base_url)
            elif notification_type == NotificationType.CLAIM_APPROVED:
                await svc.notify_claim_approved(user_id, item_name, claim_id, base_url)
            elif notification_type == NotificationType.CLAIM_REJECTED:
                await svc.notify_claim_rejected(
                    user_id, item_name, claim_id, reason or "No reason provided"
                )
        except Exception as e:
            logger.error(f"[BG] claim notification failed: {e}")

    background_tasks.add_task(_task)
