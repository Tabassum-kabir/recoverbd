# backend/app/repositories/claim_repository.py
import uuid
from typing import Optional
from sqlalchemy import select, update, func
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.claim import Claim, ClaimStatus


class ClaimRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(self, **kwargs) -> Claim:
        claim = Claim(**kwargs)
        self.db.add(claim)
        await self.db.flush()
        await self.db.refresh(claim)
        return claim

    async def get_by_id(self, claim_id: uuid.UUID) -> Optional[Claim]:
        result = await self.db.execute(
            select(Claim).where(Claim.id == claim_id)
        )
        return result.scalar_one_or_none()

    async def get_by_claimant(
        self,
        user_id: uuid.UUID,
        skip: int = 0,
        limit: int = 20,
        status: Optional[ClaimStatus] = None,
    ) -> list[Claim]:
        query = select(Claim).where(Claim.claimant_id == user_id)
        if status:
            query = query.where(Claim.status == status)
        query = query.offset(skip).limit(limit).order_by(Claim.created_at.desc())
        result = await self.db.execute(query)
        return list(result.scalars().all())

    async def get_by_match(self, match_id: uuid.UUID) -> list[Claim]:
        result = await self.db.execute(
            select(Claim)
            .where(Claim.match_id == match_id)
            .order_by(Claim.created_at.desc())
        )
        return list(result.scalars().all())

    async def already_claimed(
        self, match_id: uuid.UUID, claimant_id: uuid.UUID
    ) -> bool:
        result = await self.db.execute(
            select(Claim.id).where(
                Claim.match_id == match_id,
                Claim.claimant_id == claimant_id,
                Claim.status.notin_(
                    [ClaimStatus.REJECTED, ClaimStatus.WITHDRAWN]
                ),
            )
        )
        return result.scalar_one_or_none() is not None

    async def update_status(
        self,
        claim_id: uuid.UUID,
        status: ClaimStatus,
        reviewed_by: Optional[uuid.UUID] = None,
        rejection_reason: Optional[str] = None,
        admin_notes: Optional[str] = None,
    ) -> Optional[Claim]:
        values: dict = {"status": status}
        if reviewed_by:
            values["reviewed_by"] = reviewed_by
        if rejection_reason:
            values["rejection_reason"] = rejection_reason
        if admin_notes:
            values["admin_notes"] = admin_notes
        await self.db.execute(
            update(Claim).where(Claim.id == claim_id).values(**values)
        )
        return await self.get_by_id(claim_id)

    async def list_all(
        self,
        skip: int = 0,
        limit: int = 20,
        status: Optional[ClaimStatus] = None,
    ) -> list[Claim]:
        query = select(Claim)
        if status:
            query = query.where(Claim.status == status)
        query = query.offset(skip).limit(limit).order_by(Claim.created_at.desc())
        result = await self.db.execute(query)
        return list(result.scalars().all())

    async def count(self, status: Optional[ClaimStatus] = None) -> int:
        query = select(func.count(Claim.id))
        if status:
            query = query.where(Claim.status == status)
        result = await self.db.execute(query)
        return result.scalar_one()
