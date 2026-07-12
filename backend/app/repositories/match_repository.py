# backend/app/repositories/match_repository.py
import uuid
from typing import Optional
from sqlalchemy import select, update, func, and_
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.match import Match, MatchStatus


class MatchRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(self, **kwargs) -> Match:
        match = Match(**kwargs)
        self.db.add(match)
        await self.db.flush()
        await self.db.refresh(match)
        return match

    async def get_by_id(self, match_id: uuid.UUID) -> Optional[Match]:
        result = await self.db.execute(
            select(Match).where(Match.id == match_id)
        )
        return result.scalar_one_or_none()

    async def get_by_lost_item(
        self,
        lost_item_id: uuid.UUID,
        status: Optional[MatchStatus] = None,
        limit: int = 10,
    ) -> list[Match]:
        query = select(Match).where(Match.lost_item_id == lost_item_id)
        if status:
            query = query.where(Match.status == status)
        query = query.order_by(Match.confidence_score.desc()).limit(limit)
        result = await self.db.execute(query)
        return list(result.scalars().all())

    async def get_by_found_item(
        self,
        found_item_id: uuid.UUID,
        status: Optional[MatchStatus] = None,
        limit: int = 10,
    ) -> list[Match]:
        query = select(Match).where(Match.found_item_id == found_item_id)
        if status:
            query = query.where(Match.status == status)
        query = query.order_by(Match.confidence_score.desc()).limit(limit)
        result = await self.db.execute(query)
        return list(result.scalars().all())

    async def pair_exists(
        self, lost_item_id: uuid.UUID, found_item_id: uuid.UUID
    ) -> bool:
        result = await self.db.execute(
            select(Match.id).where(
                and_(
                    Match.lost_item_id == lost_item_id,
                    Match.found_item_id == found_item_id,
                )
            )
        )
        return result.scalar_one_or_none() is not None

    async def update_status(
        self, match_id: uuid.UUID, status: MatchStatus, reviewed_by: Optional[uuid.UUID] = None
    ) -> Optional[Match]:
        values: dict = {"status": status}
        if reviewed_by:
            values["reviewed_by"] = reviewed_by
        await self.db.execute(
            update(Match).where(Match.id == match_id).values(**values)
        )
        return await self.get_by_id(match_id)

    async def get_top_matches_for_user(
        self, user_id: uuid.UUID, limit: int = 20
    ) -> list[Match]:
        from app.models.lost_item import LostItem
        result = await self.db.execute(
            select(Match)
            .join(LostItem, Match.lost_item_id == LostItem.id)
            .where(
                LostItem.user_id == user_id,
                Match.status == MatchStatus.PENDING,
                Match.confidence_score >= 0.3,
            )
            .order_by(Match.confidence_score.desc())
            .limit(limit)
        )
        return list(result.scalars().all())

    async def count(self, status: Optional[MatchStatus] = None) -> int:
        query = select(func.count(Match.id))
        if status:
            query = query.where(Match.status == status)
        result = await self.db.execute(query)
        return result.scalar_one()
