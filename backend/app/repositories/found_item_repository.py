# backend/app/repositories/found_item_repository.py
import uuid
from typing import Optional
from sqlalchemy import select, update, func, or_
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.found_item import FoundItem, FoundItemStatus
from app.models.lost_item import ItemCategory


class FoundItemRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(self, **kwargs) -> FoundItem:
        item = FoundItem(**kwargs)
        self.db.add(item)
        await self.db.flush()
        await self.db.refresh(item)
        return item

    async def get_by_id(self, item_id: uuid.UUID) -> Optional[FoundItem]:
        result = await self.db.execute(
            select(FoundItem).where(FoundItem.id == item_id)
        )
        return result.scalar_one_or_none()

    async def get_by_user(
        self,
        user_id: uuid.UUID,
        skip: int = 0,
        limit: int = 20,
        status: Optional[FoundItemStatus] = None,
    ) -> list[FoundItem]:
        query = select(FoundItem).where(FoundItem.user_id == user_id)
        if status:
            query = query.where(FoundItem.status == status)
        query = query.offset(skip).limit(limit).order_by(FoundItem.created_at.desc())
        result = await self.db.execute(query)
        return list(result.scalars().all())

    async def get_by_organization(
        self,
        org_id: uuid.UUID,
        skip: int = 0,
        limit: int = 20,
    ) -> list[FoundItem]:
        query = (
            select(FoundItem)
            .where(FoundItem.organization_id == org_id)
            .offset(skip)
            .limit(limit)
            .order_by(FoundItem.created_at.desc())
        )
        result = await self.db.execute(query)
        return list(result.scalars().all())

    async def list_all(
        self,
        skip: int = 0,
        limit: int = 20,
        category: Optional[ItemCategory] = None,
        status: Optional[FoundItemStatus] = None,
        division: Optional[str] = None,
        district: Optional[str] = None,
        keyword: Optional[str] = None,
    ) -> list[FoundItem]:
        query = select(FoundItem)
        if category:
            query = query.where(FoundItem.category == category)
        if status:
            query = query.where(FoundItem.status == status)
        else:
            query = query.where(FoundItem.status == FoundItemStatus.AVAILABLE)
        if division:
            query = query.where(FoundItem.found_division == division)
        if district:
            query = query.where(FoundItem.found_district == district)
        if keyword:
            query = query.where(
                or_(
                    FoundItem.title.ilike(f"%{keyword}%"),
                    FoundItem.description.ilike(f"%{keyword}%"),
                    FoundItem.brand.ilike(f"%{keyword}%"),
                )
            )
        query = query.offset(skip).limit(limit).order_by(FoundItem.created_at.desc())
        result = await self.db.execute(query)
        return list(result.scalars().all())

    async def update(self, item_id: uuid.UUID, **kwargs) -> Optional[FoundItem]:
        await self.db.execute(
            update(FoundItem).where(FoundItem.id == item_id).values(**kwargs)
        )
        return await self.get_by_id(item_id)

    async def increment_view(self, item_id: uuid.UUID) -> None:
        await self.db.execute(
            update(FoundItem)
            .where(FoundItem.id == item_id)
            .values(view_count=FoundItem.view_count + 1)
        )

    async def update_embedding(
        self, item_id: uuid.UUID, embedding: list[float]
    ) -> None:
        await self.db.execute(
            update(FoundItem)
            .where(FoundItem.id == item_id)
            .values(text_embedding=embedding)
        )

    async def get_active_without_embedding(self) -> list[FoundItem]:
        result = await self.db.execute(
            select(FoundItem).where(
                FoundItem.status == FoundItemStatus.AVAILABLE,
                FoundItem.text_embedding.is_(None),
            )
        )
        return list(result.scalars().all())

    async def count(
        self,
        status: Optional[FoundItemStatus] = None,
        category: Optional[ItemCategory] = None,
    ) -> int:
        query = select(func.count(FoundItem.id))
        if status:
            query = query.where(FoundItem.status == status)
        if category:
            query = query.where(FoundItem.category == category)
        result = await self.db.execute(query)
        return result.scalar_one()
