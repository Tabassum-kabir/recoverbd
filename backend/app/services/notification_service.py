import uuid
from typing import Optional
from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.notification import NotificationType, NotificationChannel
from app.models.user import User
from app.repositories.notification_repository import NotificationRepository
from app.schemas.notification import (
    NotificationCreate,
    NotificationResponse,
    NotificationListResponse,
)
from app.services.email_service import email_service
from app.core.exceptions import NotFoundException


class NotificationService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.repo = NotificationRepository(db)

    # ─── Internal helpers ──────────────────────────────────────────────────────

    async def _get_user(self, user_id: uuid.UUID) -> Optional[User]:
        from sqlalchemy import select
        result = await self.db.execute(select(User).where(User.id == user_id))
        return result.scalar_one_or_none()

    async def _dispatch_email(
        self,
        notification_type: NotificationType,
        user: User,
        extra_data: dict,
    ) -> bool:
        try:
            if notification_type == NotificationType.MATCH_FOUND:
                return email_service.send_match_found(
                    to_email=user.email,
                    to_name=user.full_name,
                    item_name=extra_data.get("item_name", "your item"),
                    confidence=extra_data.get("confidence", 0.0),
                    item_url=extra_data.get("action_url", ""),
                )
            elif notification_type == NotificationType.CLAIM_SUBMITTED:
                return email_service.send_claim_submitted(
                    to_email=user.email,
                    to_name=user.full_name,
                    item_name=extra_data.get("item_name", "your item"),
                    claim_url=extra_data.get("action_url", ""),
                )
            elif notification_type == NotificationType.CLAIM_APPROVED:
                return email_service.send_claim_approved(
                    to_email=user.email,
                    to_name=user.full_name,
                    item_name=extra_data.get("item_name", "your item"),
                    claim_url=extra_data.get("action_url", ""),
                )
            elif notification_type == NotificationType.CLAIM_REJECTED:
                return email_service.send_claim_rejected(
                    to_email=user.email,
                    to_name=user.full_name,
                    item_name=extra_data.get("item_name", "your item"),
                    reason=extra_data.get("reason", "No reason provided"),
                )
            elif notification_type == NotificationType.ORG_VERIFIED:
                return email_service.send_org_verified(
                    to_email=user.email,
                    to_name=user.full_name,
                    org_name=extra_data.get("org_name", "your organization"),
                )
            elif notification_type == NotificationType.ORG_REJECTED:
                return email_service.send_org_rejected(
                    to_email=user.email,
                    to_name=user.full_name,
                    org_name=extra_data.get("org_name", "your organization"),
                    reason=extra_data.get("reason", "No reason provided"),
                )
        except Exception as e:
            logger.error(f"Email dispatch failed [{notification_type}]: {e}")
        return False

    # ─── Core create ───────────────────────────────────────────────────────────

    async def create_notification(
        self,
        user_id: uuid.UUID,
        type: NotificationType,
        title: str,
        message: str,
        channel: NotificationChannel = NotificationChannel.IN_APP,
        reference_id: Optional[uuid.UUID] = None,
        reference_type: Optional[str] = None,
        action_url: Optional[str] = None,
        extra_data: Optional[dict] = None,
    ) -> NotificationResponse:
        data = NotificationCreate(
            user_id=user_id,
            type=type,
            title=title,
            message=message,
            channel=channel,
            reference_id=reference_id,
            reference_type=reference_type,
            action_url=action_url,
            extra_data=extra_data,
        )
        notification = await self.repo.create(data)

        # Send email if channel requires it
        if channel in (NotificationChannel.EMAIL,):
            user = await self._get_user(user_id)
            if user and extra_data:
                sent = await self._dispatch_email(type, user, {**(extra_data or {}), "action_url": action_url})
                if sent:
                    await self.repo.mark_as_sent(notification.id)

        logger.info(f"Notification created [{type}] → user {user_id}")
        return NotificationResponse.model_validate(notification)

    # ─── Domain helpers ────────────────────────────────────────────────────────

    async def notify_match_found(
        self,
        user_id: uuid.UUID,
        item_name: str,
        confidence: float,
        match_id: uuid.UUID,
        base_url: str = "http://localhost:3000",
    ) -> NotificationResponse:
        action_url = f"{base_url}/matches/{match_id}"
        return await self.create_notification(
            user_id=user_id,
            type=NotificationType.MATCH_FOUND,
            title="Potential Match Found!",
            message=f"A match was found for '{item_name}' with {confidence:.1f}% confidence.",
            channel=NotificationChannel.EMAIL,
            reference_id=match_id,
            reference_type="match",
            action_url=action_url,
            extra_data={"item_name": item_name, "confidence": confidence},
        )

    async def notify_claim_submitted(
        self,
        user_id: uuid.UUID,
        item_name: str,
        claim_id: uuid.UUID,
        base_url: str = "http://localhost:3000",
    ) -> NotificationResponse:
        action_url = f"{base_url}/claims/{claim_id}"
        return await self.create_notification(
            user_id=user_id,
            type=NotificationType.CLAIM_SUBMITTED,
            title="Claim Submitted",
            message=f"Your claim for '{item_name}' is under review.",
            channel=NotificationChannel.EMAIL,
            reference_id=claim_id,
            reference_type="claim",
            action_url=action_url,
            extra_data={"item_name": item_name},
        )

    async def notify_claim_approved(
        self,
        user_id: uuid.UUID,
        item_name: str,
        claim_id: uuid.UUID,
        base_url: str = "http://localhost:3000",
    ) -> NotificationResponse:
        action_url = f"{base_url}/claims/{claim_id}"
        return await self.create_notification(
            user_id=user_id,
            type=NotificationType.CLAIM_APPROVED,
            title="Claim Approved ✅",
            message=f"Your claim for '{item_name}' has been approved!",
            channel=NotificationChannel.EMAIL,
            reference_id=claim_id,
            reference_type="claim",
            action_url=action_url,
            extra_data={"item_name": item_name},
        )

    async def notify_claim_rejected(
        self,
        user_id: uuid.UUID,
        item_name: str,
        claim_id: uuid.UUID,
        reason: str,
    ) -> NotificationResponse:
        return await self.create_notification(
            user_id=user_id,
            type=NotificationType.CLAIM_REJECTED,
            title="Claim Rejected",
            message=f"Your claim for '{item_name}' was rejected. Reason: {reason}",
            channel=NotificationChannel.EMAIL,
            reference_id=claim_id,
            reference_type="claim",
            extra_data={"item_name": item_name, "reason": reason},
        )

    async def notify_org_verified(
        self,
        user_id: uuid.UUID,
        org_name: str,
        org_id: uuid.UUID,
    ) -> NotificationResponse:
        return await self.create_notification(
            user_id=user_id,
            type=NotificationType.ORG_VERIFIED,
            title="Organization Verified ✅",
            message=f"'{org_name}' has been verified on RecoverBD.",
            channel=NotificationChannel.EMAIL,
            reference_id=org_id,
            reference_type="organization",
            extra_data={"org_name": org_name},
        )

    async def notify_org_rejected(
        self,
        user_id: uuid.UUID,
        org_name: str,
        org_id: uuid.UUID,
        reason: str,
    ) -> NotificationResponse:
        return await self.create_notification(
            user_id=user_id,
            type=NotificationType.ORG_REJECTED,
            title="Organization Rejected",
            message=f"'{org_name}' was not verified. Reason: {reason}",
            channel=NotificationChannel.EMAIL,
            reference_id=org_id,
            reference_type="organization",
            extra_data={"org_name": org_name, "reason": reason},
        )

    async def notify_claim_received(
        self,
        user_id: uuid.UUID,
        item_name: str,
        claim_id: uuid.UUID,
        base_url: str = "http://localhost:3000",
    ) -> NotificationResponse:
        action_url = f"{base_url}/claims/{claim_id}"
        return await self.create_notification(
            user_id=user_id,
            type=NotificationType.CLAIM_RECEIVED,
            title="New Claim Received",
            message=f"Someone has submitted a claim for '{item_name}' that you found.",
            channel=NotificationChannel.EMAIL,
            reference_id=claim_id,
            reference_type="claim",
            action_url=action_url,
            extra_data={"item_name": item_name},
        )

    # ─── Query methods ─────────────────────────────────────────────────────────

    async def get_user_notifications(
        self,
        user_id: uuid.UUID,
        skip: int = 0,
        limit: int = 20,
        unread_only: bool = False,
    ) -> NotificationListResponse:
        notifications = await self.repo.get_by_user(user_id, skip, limit, unread_only)
        total = await self.repo.count_by_user(user_id)
        unread = await self.repo.count_unread(user_id)
        return NotificationListResponse(
            notifications=[NotificationResponse.model_validate(n) for n in notifications],
            total=total,
            unread_count=unread,
        )

    async def mark_as_read(
        self, notification_id: uuid.UUID, user_id: uuid.UUID
    ) -> NotificationResponse:
        notification = await self.repo.mark_as_read(notification_id, user_id)
        if not notification:
            raise NotFoundException("Notification not found")
        return NotificationResponse.model_validate(notification)

    async def mark_all_as_read(self, user_id: uuid.UUID) -> dict:
        count = await self.repo.mark_all_as_read(user_id)
        return {"marked_read": count}

    async def delete_notification(
        self, notification_id: uuid.UUID, user_id: uuid.UUID
    ) -> None:
        deleted = await self.repo.delete(notification_id, user_id)
        if not deleted:
            raise NotFoundException("Notification not found")
