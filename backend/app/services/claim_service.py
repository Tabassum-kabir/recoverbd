# backend/app/services/claim_service.py
import uuid
from sqlalchemy.ext.asyncio import AsyncSession
from loguru import logger

from app.repositories.claim_repository import ClaimRepository
from app.repositories.match_repository import MatchRepository
from app.models.claim import Claim, ClaimStatus
from app.core.exceptions import (
    NotFoundException, ForbiddenException, ConflictException, ValidationException
)


class ClaimService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.repo = ClaimRepository(db)
        self.match_repo = MatchRepository(db)

    async def submit_claim(
        self,
        match_id: uuid.UUID,
        claimant_id: uuid.UUID,
        description: str,
        proof_description: str = None,
        contact_preference: str = "email",
    ) -> Claim:
        match = await self.match_repo.get_by_id(match_id)
        if not match:
            raise NotFoundException("Match not found")

        if await self.repo.already_claimed(match_id, claimant_id):
            raise ConflictException("You have already submitted a claim for this match")

        claim = await self.repo.create(
            match_id=match_id,
            claimant_id=claimant_id,
            description=description,
            proof_description=proof_description,
            contact_preference=contact_preference,
            status=ClaimStatus.SUBMITTED,
        )
        logger.info(f"Claim submitted: {claim.id} for match {match_id}")
        return claim

    async def get_by_id(self, claim_id: uuid.UUID, user_id: uuid.UUID) -> Claim:
        claim = await self.repo.get_by_id(claim_id)
        if not claim:
            raise NotFoundException("Claim not found")
        if claim.claimant_id != user_id:
            raise ForbiddenException("You do not own this claim")
        return claim

    async def get_user_claims(
        self,
        user_id: uuid.UUID,
        skip: int = 0,
        limit: int = 20,
        status: ClaimStatus = None,
    ) -> list[Claim]:
        return await self.repo.get_by_claimant(user_id, skip, limit, status)

    async def approve_claim(
        self, claim_id: uuid.UUID, reviewer_id: uuid.UUID, admin_notes: str = None
    ) -> Claim:
        claim = await self.repo.get_by_id(claim_id)
        if not claim:
            raise NotFoundException("Claim not found")
        if claim.status not in [ClaimStatus.SUBMITTED, ClaimStatus.UNDER_REVIEW]:
            raise ValidationException(f"Cannot approve a claim with status: {claim.status}")
        updated = await self.repo.update_status(
            claim_id,
            ClaimStatus.APPROVED,
            reviewed_by=reviewer_id,
            admin_notes=admin_notes,
        )
        logger.info(f"Claim approved: {claim_id} by {reviewer_id}")
        return updated

    async def reject_claim(
        self,
        claim_id: uuid.UUID,
        reviewer_id: uuid.UUID,
        rejection_reason: str,
        admin_notes: str = None,
    ) -> Claim:
        claim = await self.repo.get_by_id(claim_id)
        if not claim:
            raise NotFoundException("Claim not found")
        if claim.status not in [ClaimStatus.SUBMITTED, ClaimStatus.UNDER_REVIEW]:
            raise ValidationException(f"Cannot reject a claim with status: {claim.status}")
        updated = await self.repo.update_status(
            claim_id,
            ClaimStatus.REJECTED,
            reviewed_by=reviewer_id,
            rejection_reason=rejection_reason,
            admin_notes=admin_notes,
        )
        logger.info(f"Claim rejected: {claim_id} by {reviewer_id}")
        return updated

    async def withdraw_claim(
        self, claim_id: uuid.UUID, user_id: uuid.UUID
    ) -> Claim:
        claim = await self.repo.get_by_id(claim_id)
        if not claim:
            raise NotFoundException("Claim not found")
        if claim.claimant_id != user_id:
            raise ForbiddenException("You do not own this claim")
        if claim.status == ClaimStatus.APPROVED:
            raise ValidationException("Cannot withdraw an approved claim")
        return await self.repo.update_status(claim_id, ClaimStatus.WITHDRAWN)

    async def list_all_claims(
        self, skip: int = 0, limit: int = 20, status: ClaimStatus = None
    ) -> list[Claim]:
        return await self.repo.list_all(skip, limit, status)
