# backend/app/repositories/organization_repository.py
import uuid
from typing import Optional
from sqlalchemy import select, update, func
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.organization import Organization, OrganizationStatus, OrganizationType


class OrganizationRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(self, **kwargs) -> Organization:
        org = Organization(**kwargs)
        self.db.add(org)
        await self.db.flush()
        await self.db.refresh(org)
        return org

    async def get_by_id(self, org_id: uuid.UUID) -> Optional[Organization]:
        result = await self.db.execute(
            select(Organization).where(Organization.id == org_id)
        )
        return result.scalar_one_or_none()

    async def get_by_user_id(self, user_id: uuid.UUID) -> Optional[Organization]:
        result = await self.db.execute(
            select(Organization).where(Organization.user_id == user_id)
        )
        return result.scalar_one_or_none()

    async def get_by_slug(self, slug: str) -> Optional[Organization]:
        result = await self.db.execute(
            select(Organization).where(Organization.slug == slug)
        )
        return result.scalar_one_or_none()

    async def slug_exists(self, slug: str) -> bool:
        result = await self.db.execute(
            select(Organization.id).where(Organization.slug == slug)
        )
        return result.scalar_one_or_none() is not None

    async def list_all(
        self,
        skip: int = 0,
        limit: int = 20,
        status: Optional[OrganizationStatus] = None,
        org_type: Optional[OrganizationType] = None,
        district: Optional[str] = None,
    ) -> list[Organization]:
        query = select(Organization)
        if status:
            query = query.where(Organization.status == status)
        if org_type:
            query = query.where(Organization.org_type == org_type)
        if district:
            query = query.where(Organization.district == district)
        query = query.offset(skip).limit(limit).order_by(Organization.created_at.desc())
        result = await self.db.execute(query)
        return list(result.scalars().all())

    async def update(self, org_id: uuid.UUID, **kwargs) -> Optional[Organization]:
        await self.db.execute(
            update(Organization).where(Organization.id == org_id).values(**kwargs)
        )
        return await self.get_by_id(org_id)

    async def count(self, status: Optional[OrganizationStatus] = None) -> int:
        query = select(func.count(Organization.id))
        if status:
            query = query.where(Organization.status == status)
        result = await self.db.execute(query)
        return result.scalar_one()
