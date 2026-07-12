# backend/app/services/lost_item_service.py
import uuid
from sqlalchemy.ext.asyncio import AsyncSession
from loguru import logger

from app.repositories.lost_item_repository import LostItemRepository
from app.models.lost_item import LostItem, ItemCategory, ItemStatus
from app.core.exceptions import (
    NotFoundException, ForbiddenException, ValidationException
)


class LostItemService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.repo = LostItemRepository(db)

    async def create(self, user_id: uuid.UUID, data: dict) -> LostItem:
        item = await self.repo.create(user_id=user_id, **data)
        logger.info(f"Lost item created: {item.id} by user {user_id}")
        return item

    async def get_by_id(self, item_id: uuid.UUID, increment_view: bool = False) -> LostItem:
        item = await self.repo.get_by_id(item_id)
        if not item:
            raise NotFoundException(f"Lost item {item_id} not found")
        if increment_view:
            await self.repo.increment_view(item_id)
        return item

    async def update(
        self, item_id: uuid.UUID, user_id: uuid.UUID, data: dict, is_admin: bool = False
    ) -> LostItem:
        item = await self.repo.get_by_id(item_id)
        if not item:
            raise NotFoundException(f"Lost item {item_id} not found")
        if not is_admin and item.user_id != user_id:
            raise ForbiddenException("You do not own this item")
        if item.status in [ItemStatus.RECOVERED, ItemStatus.CLOSED]:
            raise ValidationException("Cannot update a closed or recovered item")

        # Clear embedding if description changed (needs re-embedding)
        if "description" in data or "title" in data:
            data["text_embedding"] = None

        updated = await self.repo.update(item_id, **data)
        logger.info(f"Lost item updated: {item_id}")
        return updated

    async def delete(
        self, item_id: uuid.UUID, user_id: uuid.UUID, is_admin: bool = False
    ) -> None:
        item = await self.repo.get_by_id(item_id)
        if not item:
            raise NotFoundException(f"Lost item {item_id} not found")
        if not is_admin and item.user_id != user_id:
            raise ForbiddenException("You do not own this item")
        await self.repo.delete(item_id)
        logger.info(f"Lost item deleted: {item_id}")

    async def list_items(
        self,
        skip: int = 0,
        limit: int = 20,
        category: ItemCategory = None,
        status: ItemStatus = None,
        division: str = None,
        district: str = None,
        keyword: str = None,
    ) -> list[LostItem]:
        return await self.repo.list_all(
            skip=skip,
            limit=limit,
            category=category,
            status=status,
            division=division,
            district=district,
            keyword=keyword,
        )

    async def get_user_items(
        self,
        user_id: uuid.UUID,
        skip: int = 0,
        limit: int = 20,
        status: ItemStatus = None,
    ) -> list[LostItem]:
        return await self.repo.get_by_user(user_id, skip, limit, status)

    async def mark_recovered(
        self, item_id: uuid.UUID, user_id: uuid.UUID
    ) -> LostItem:
        item = await self.repo.get_by_id(item_id)
        if not item:
            raise NotFoundException(f"Lost item {item_id} not found")
        if item.user_id != user_id:
            raise ForbiddenException("You do not own this item")
        return await self.repo.update(item_id, status=ItemStatus.RECOVERED)
