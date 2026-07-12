# backend/app/repositories/lost_item_repository.py
import uuid
from typing import Optional
from sqlalchemy import select, update, func, or_
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.lost_item import LostItem, ItemCategory, ItemStatus


class LostItemRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(self, **kwargs) -> LostItem:
        item = LostItem(**kwargs)
        self.db.add(item)
        await self.db.flush()
        await self.db.refresh(item)
        return item

    async def get_by_id(self, item_id: uuid.UUID) -> Optional[LostItem]:
        result = await self.db.execute(
            select(LostItem).where(LostItem.id == item_id)
        )
        return result.scalar_one_or_none()

    async def get_by_user(
        self,
        user_id: uuid.UUID,
        skip: int = 0,
        limit: int = 20,
        status: Optional[ItemStatus] = None,
    ) -> list[LostItem]:
        query = select(LostItem).where(LostItem.user_id == user_id)
        if status:
            query = query.where(LostItem.status == status)
        query = query.offset(skip).limit(limit).order_by(LostItem.created_at.desc())
        result = await self.db.execute(query)
        return list(result.scalars().all())

    async def list_all(
        self,
        skip: int = 0,
        limit: int = 20,
        category: Optional[ItemCategory] = None,
        status: Optional[ItemStatus] = None,
        division: Optional[str] = None,
        district: Optional[str] = None,
        keyword: Optional[str] = None,
    ) -> list[LostItem]:
        query = select(LostItem)
        if category:
            query = query.where(LostItem.category == category)
        if status:
            query = query.where(LostItem.status == status)
        else:
            query = query.where(LostItem.status == ItemStatus.ACTIVE)
        if division:
            query = query.where(LostItem.lost_division == division)
        if district:
            query = query.where(LostItem.lost_district == district)
        if keyword:
            query = query.where(
                or_(
                    LostItem.title.ilike(f"%{keyword}%"),
                    LostItem.description.ilike(f"%{keyword}%"),
                    LostItem.brand.ilike(f"%{keyword}%"),
                )
            )
        query = query.offset(skip).limit(limit).order_by(LostItem.created_at.desc())
        result = await self.db.execute(query)
        return list(result.scalars().all())

    async def update(self, item_id: uuid.UUID, **kwargs) -> Optional[LostItem]:
        await self.db.execute(
            update(LostItem).where(LostItem.id == item_id).values(**kwargs)
        )
        return await self.get_by_id(item_id)

    async def increment_view(self, item_id: uuid.UUID) -> None:
        await self.db.execute(
            update(LostItem)
            .where(LostItem.id == item_id)
            .values(view_count=LostItem.view_count + 1)
        )

    async def update_embedding(
        self, item_id: uuid.UUID, embedding: list[float]
    ) -> None:
        await self.db.execute(
            update(LostItem)
            .where(LostItem.id == item_id)
            .values(text_embedding=embedding)
        )

    async def get_active_without_embedding(self) -> list[LostItem]:
        result = await self.db.execute(
            select(LostItem).where(
                LostItem.status == ItemStatus.ACTIVE,
                LostItem.text_embedding.is_(None),
            )
        )
        return list(result.scalars().all())

    async def count(
        self,
        status: Optional[ItemStatus] = None,
        category: Optional[ItemCategory] = None,
    ) -> int:
        query = select(func.count(LostItem.id))
        if status:
            query = query.where(LostItem.status == status)
        if category:
            query = query.where(LostItem.category == category)
        result = await self.db.execute(query)
        return result.scalar_one()

    async def delete(self, item_id: uuid.UUID) -> bool:
        item = await self.get_by_id(item_id)
        if not item:
            return False
        await self.db.delete(item)
        return True
