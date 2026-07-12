# backend/app/services/match_service.py
import uuid
from sqlalchemy.ext.asyncio import AsyncSession
from loguru import logger

from app.repositories.match_repository import MatchRepository
from app.repositories.lost_item_repository import LostItemRepository
from app.repositories.found_item_repository import FoundItemRepository
from app.models.match import Match, MatchStatus
from app.core.exceptions import NotFoundException, ForbiddenException, ConflictException


class MatchService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.repo = MatchRepository(db)
        self.lost_repo = LostItemRepository(db)
        self.found_repo = FoundItemRepository(db)

    async def create_match(
        self,
        lost_item_id: uuid.UUID,
        found_item_id: uuid.UUID,
        scores: dict,
        explanation: dict = None,
        reasoning: str = None,
    ) -> Match:
        """Create a match between a lost and found item."""
        if await self.repo.pair_exists(lost_item_id, found_item_id):
            raise ConflictException("Match already exists for this pair")

        confidence = (
            scores.get("text", 0.0) * 0.30 +
            scores.get("image", 0.0) * 0.25 +
            scores.get("location", 0.0) * 0.20 +
            scores.get("date", 0.0) * 0.10 +
            scores.get("category", 0.0) * 0.08 +
            scores.get("attribute", 0.0) * 0.07
        )

        match = await self.repo.create(
            lost_item_id=lost_item_id,
            found_item_id=found_item_id,
            confidence_score=round(confidence, 4),
            text_similarity=scores.get("text", 0.0),
            image_similarity=scores.get("image", 0.0),
            location_similarity=scores.get("location", 0.0),
            date_similarity=scores.get("date", 0.0),
            category_similarity=scores.get("category", 0.0),
            attribute_similarity=scores.get("attribute", 0.0),
            match_explanation=explanation,
            ai_reasoning=reasoning,
            is_auto_generated=True,
        )
        logger.info(
            f"Match created: {match.id} | "
            f"lost={lost_item_id} found={found_item_id} "
            f"confidence={confidence:.2%}"
        )
        return match

    async def get_by_id(self, match_id: uuid.UUID) -> Match:
        match = await self.repo.get_by_id(match_id)
        if not match:
            raise NotFoundException(f"Match {match_id} not found")
        return match

    async def get_matches_for_lost_item(
        self, lost_item_id: uuid.UUID, user_id: uuid.UUID
    ) -> list[Match]:
        item = await self.lost_repo.get_by_id(lost_item_id)
        if not item:
            raise NotFoundException("Lost item not found")
        if item.user_id != user_id:
            raise ForbiddenException("You do not own this item")
        return await self.repo.get_by_lost_item(lost_item_id)

    async def get_user_matches(
        self, user_id: uuid.UUID, limit: int = 20
    ) -> list[Match]:
        return await self.repo.get_top_matches_for_user(user_id, limit)

    async def confirm_match(
        self, match_id: uuid.UUID, reviewer_id: uuid.UUID
    ) -> Match:
        match = await self.repo.get_by_id(match_id)
        if not match:
            raise NotFoundException("Match not found")
        return await self.repo.update_status(
            match_id, MatchStatus.CONFIRMED, reviewed_by=reviewer_id
        )

    async def reject_match(
        self, match_id: uuid.UUID, reviewer_id: uuid.UUID
    ) -> Match:
        match = await self.repo.get_by_id(match_id)
        if not match:
            raise NotFoundException("Match not found")
        return await self.repo.update_status(
            match_id, MatchStatus.REJECTED, reviewed_by=reviewer_id
        )
