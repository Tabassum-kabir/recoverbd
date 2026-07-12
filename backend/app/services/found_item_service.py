# backend/app/services/found_item_service.py
import uuid
from sqlalchemy.ext.asyncio import AsyncSession
from loguru import logger

from app.repositories.found_item_repository import FoundItemRepository
from app.models.found_item import FoundItem, FoundItemStatus
from app.models.lost_item import ItemCategory
from app.core.exceptions import (
    NotFoundException, ForbiddenException, ValidationException
)


class FoundItemService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.repo = FoundItemRepository(db)

    async def create(self, user_id: uuid.UUID, data: dict) -> FoundItem:
        item = await self.repo.create(user_id=user_id, **data)
        logger.info(f"Found item created: {item.id} by user {user_id}")
        return item

    async def get_by_id(
        self, item_id: uuid.UUID, increment_view: bool = False
    ) -> FoundItem:
        item = await self.repo.get_by_id(item_id)
        if not item:
            raise NotFoundException(f"Found item {item_id} not found")
        if increment_view:
            await self.repo.increment_view(item_id)
        return item

    async def update(
        self, item_id: uuid.UUID, user_id: uuid.UUID, data: dict, is_admin: bool = False
    ) -> FoundItem:
        item = await self.repo.get_by_id(item_id)
        if not item:
            raise NotFoundException(f"Found item {item_id} not found")
        if not is_admin and item.user_id != user_id:
            raise ForbiddenException("You do not own this item")
        if item.status in [FoundItemStatus.RETURNED, FoundItemStatus.CLOSED]:
            raise ValidationException("Cannot update a closed or returned item")
        if "description" in data or "title" in data:
            data["text_embedding"] = None
        updated = await self.repo.update(item_id, **data)
        logger.info(f"Found item updated: {item_id}")
        return updated

    async def list_items(
        self,
        skip: int = 0,
        limit: int = 20,
        category: ItemCategory = None,
        status: FoundItemStatus = None,
        division: str = None,
        district: str = None,
        keyword: str = None,
    ) -> list[FoundItem]:
        return await self.repo.list_all(
            skip=skip, limit=limit, category=category,
            status=status, division=division,
            district=district, keyword=keyword,
        )

    async def get_user_items(
        self, user_id: uuid.UUID, skip: int = 0, limit: int = 20
    ) -> list[FoundItem]:
        return await self.repo.get_by_user(user_id, skip, limit)

    async def get_organization_items(
        self, org_id: uuid.UUID, skip: int = 0, limit: int = 20
    ) -> list[FoundItem]:
        return await self.repo.get_by_organization(org_id, skip, limit)
