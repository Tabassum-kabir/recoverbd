# backend/app/services/ai_service.py
"""
AI Service - orchestrates all AI components.
Handles embedding generation, match computation, and FAISS indexing.
"""
from __future__ import annotations

import uuid
from typing import Optional
from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.ai.text_matcher import text_matcher
from app.ai.image_matcher import image_matcher
from app.ai.match_engine import match_engine, MIN_CONFIDENCE_THRESHOLD
from app.ai.faiss_index import lost_items_index, found_items_index
from app.models.lost_item import LostItem, ItemStatus
from app.models.found_item import FoundItem, FoundItemStatus
from app.models.image import Image
from app.models.match import Match
from app.repositories.lost_item_repository import LostItemRepository
from app.repositories.found_item_repository import FoundItemRepository
from app.repositories.match_repository import MatchRepository
from app.services.notification_service import NotificationService
from app.models.notification import NotificationType


class AIService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.lost_repo = LostItemRepository(db)
        self.found_repo = FoundItemRepository(db)
        self.match_repo = MatchRepository(db)

    # ─── Embedding Generation ──────────────────────────────────────────────────

    async def generate_lost_item_embedding(
        self, item: LostItem
    ) -> list[float]:
        """Generate and store text embedding for a lost item."""
        item_dict = {
            "title": item.title,
            "description": item.description,
            "category": str(item.category),
            "brand": item.brand,
            "model": item.model,
            "color": item.color,
            "size": item.size,
            "distinctive_features": item.distinctive_features,
            "subcategory": item.subcategory,
        }
        text = text_matcher.build_item_text(item_dict)
        embedding = text_matcher.encode(text)

        # Persist embedding
        await self.lost_repo.update_embedding(item.id, embedding)

        # Add to FAISS index
        lost_items_index.add(str(item.id), embedding)

        return embedding

    async def generate_found_item_embedding(
        self, item: FoundItem
    ) -> list[float]:
        """Generate and store text embedding for a found item."""
        item_dict = {
            "title": item.title,
            "description": item.description,
            "category": str(item.category),
            "brand": item.brand,
            "model": item.model,
            "color": item.color,
            "size": item.size,
            "distinctive_features": item.distinctive_features,
            "subcategory": item.subcategory,
        }
        text = text_matcher.build_item_text(item_dict)
        embedding = text_matcher.encode(text)

        await self.found_repo.update_embedding(item.id, embedding)
        found_items_index.add(str(item.id), embedding)

        return embedding

    # ─── Image Embeddings ──────────────────────────────────────────────────────

    async def get_item_image_embeddings(
        self, item_id: uuid.UUID, item_type: str
    ) -> list[list[float]]:
        """Fetch pre-computed image embeddings for an item."""
        from sqlalchemy import and_
        result = await self.db.execute(
            select(Image).where(
                and_(
                    Image.item_id == item_id,
                    Image.item_type == item_type,
                    Image.image_embedding.isnot(None),
                )
            )
        )
        images = result.scalars().all()
        return [img.image_embedding for img in images if img.image_embedding]

    # ─── Match Generation ──────────────────────────────────────────────────────

    async def find_matches_for_lost_item(
        self,
        lost_item: LostItem,
        top_k: int = 20,
    ) -> list[Match]:
        """
        Find and create matches for a lost item against all active found items.

        Steps:
        1. Generate embedding for lost item if missing
        2. Use FAISS to find candidate found items
        3. Compute full match score for each candidate
        4. Create match records for those above threshold
        5. Notify the user of new matches
        """
        created_matches = []

        # Ensure embedding exists
        if not lost_item.text_embedding:
            embedding = await self.generate_lost_item_embedding(lost_item)
        else:
            embedding = lost_item.text_embedding

        # FAISS search for candidates
        candidates = found_items_index.search(
            embedding, top_k=top_k, min_score=0.2
        )

        if not candidates:
            # Fallback: get recent found items in same category
            found_items = await self.found_repo.list_all(
                limit=50,
                category=lost_item.category,
                status=FoundItemStatus.AVAILABLE,
            )
            candidates = [(str(item.id), 0.0) for item in found_items]

        logger.info(
            f"Found {len(candidates)} candidates for lost item {lost_item.id}"
        )

        lost_dict = self._item_to_dict(lost_item, "lost")

        for found_id_str, _ in candidates:
            try:
                found_id = uuid.UUID(found_id_str)
                found_item = await self.found_repo.get_by_id(found_id)

                if not found_item or found_item.status != FoundItemStatus.AVAILABLE:
                    continue

                # Skip if match already exists
                if await self.match_repo.pair_exists(lost_item.id, found_id):
                    continue

                found_dict = self._item_to_dict(found_item, "found")

                # Get image embeddings
                lost_img_embs = await self.get_item_image_embeddings(
                    lost_item.id, "lost"
                )
                found_img_embs = await self.get_item_image_embeddings(
                    found_id, "found"
                )

                # Compute full match score
                scores = await match_engine.compute_match_score(
                    lost_dict,
                    found_dict,
                    lost_img_embs or None,
                    found_img_embs or None,
                )

                if scores.confidence < MIN_CONFIDENCE_THRESHOLD:
                    continue

                # Create match record
                match = await self.match_repo.create(
                    lost_item_id=lost_item.id,
                    found_item_id=found_id,
                    confidence_score=scores.confidence,
                    text_similarity=scores.text,
                    image_similarity=scores.image,
                    location_similarity=scores.location,
                    date_similarity=scores.date,
                    category_similarity=scores.category,
                    attribute_similarity=scores.attribute,
                    match_explanation=scores.explanation,
                    ai_reasoning=scores.reasoning,
                    is_auto_generated=True,
                )
                created_matches.append(match)

                # Notify the lost item owner
                notif_service = NotificationService(self.db)
                await notif_service.notify_match_found(
                    user_id=lost_item.user_id,
                    item_name=lost_item.title,
                    confidence=scores.confidence,
                    match_id=match.id,
                )

                logger.info(
                    f"Match created: {match.id} | "
                    f"confidence={scores.confidence:.2%}"
                )

            except Exception as exc:
                logger.error(f"Match creation failed for {found_id_str}: {exc}")
                continue

        return created_matches

    async def find_matches_for_found_item(
        self,
        found_item: FoundItem,
        top_k: int = 20,
    ) -> list[Match]:
        """Find matches for a newly reported found item."""
        created_matches = []

        if not found_item.text_embedding:
            embedding = await self.generate_found_item_embedding(found_item)
        else:
            embedding = found_item.text_embedding

        candidates = lost_items_index.search(
            embedding, top_k=top_k, min_score=0.2
        )

        if not candidates:
            lost_items = await self.lost_repo.list_all(
                limit=50,
                category=found_item.category,
                status=ItemStatus.ACTIVE,
            )
            candidates = [(str(item.id), 0.0) for item in lost_items]

        found_dict = self._item_to_dict(found_item, "found")

        for lost_id_str, _ in candidates:
            try:
                lost_id = uuid.UUID(lost_id_str)
                lost_item = await self.lost_repo.get_by_id(lost_id)

                if not lost_item or lost_item.status != ItemStatus.ACTIVE:
                    continue

                if await self.match_repo.pair_exists(lost_id, found_item.id):
                    continue

                lost_dict = self._item_to_dict(lost_item, "lost")

                lost_img_embs = await self.get_item_image_embeddings(lost_id, "lost")
                found_img_embs = await self.get_item_image_embeddings(found_item.id, "found")

                scores = await match_engine.compute_match_score(
                    lost_dict, found_dict,
                    lost_img_embs or None,
                    found_img_embs or None,
                )

                if scores.confidence < MIN_CONFIDENCE_THRESHOLD:
                    continue

                match = await self.match_repo.create(
                    lost_item_id=lost_id,
                    found_item_id=found_item.id,
                    confidence_score=scores.confidence,
                    text_similarity=scores.text,
                    image_similarity=scores.image,
                    location_similarity=scores.location,
                    date_similarity=scores.date,
                    category_similarity=scores.category,
                    attribute_similarity=scores.attribute,
                    match_explanation=scores.explanation,
                    ai_reasoning=scores.reasoning,
                    is_auto_generated=True,
                )
                created_matches.append(match)

                notif_service = NotificationService(self.db)
                await notif_service.notify_match_found(
                    user_id=lost_item.user_id,
                    item_name=lost_item.title,
                    confidence=scores.confidence,
                    match_id=match.id,
                )

            except Exception as exc:
                logger.error(f"Match creation failed for {lost_id_str}: {exc}")
                continue

        return created_matches

    # ─── Semantic Search ───────────────────────────────────────────────────────

    async def semantic_search_found_items(
        self,
        query: str,
        top_k: int = 10,
    ) -> list[tuple[uuid.UUID, float]]:
        """
        Search found items using semantic similarity.

        Args:
            query: Natural language search query.
            top_k: Number of results to return.

        Returns:
            List of (found_item_id, score) tuples.
        """
        embedding = text_matcher.encode(query)
        results = found_items_index.search(embedding, top_k=top_k, min_score=0.2)
        return [(uuid.UUID(item_id), score) for item_id, score in results]

    async def semantic_search_lost_items(
        self,
        query: str,
        top_k: int = 10,
    ) -> list[tuple[uuid.UUID, float]]:
        """Search lost items using semantic similarity."""
        embedding = text_matcher.encode(query)
        results = lost_items_index.search(embedding, top_k=top_k, min_score=0.2)
        return [(uuid.UUID(item_id), score) for item_id, score in results]

    # ─── Index Management ──────────────────────────────────────────────────────

    async def rebuild_faiss_index(self) -> dict:
        """
        Rebuild FAISS indexes from all items in the database.
        Call this on startup or after bulk imports.
        """
        lost_count = 0
        found_count = 0

        # Index all active lost items
        lost_items = await self.lost_repo.list_all(
            limit=10000, status=ItemStatus.ACTIVE
        )
        for item in lost_items:
            if item.text_embedding:
                lost_items_index.add(str(item.id), item.text_embedding)
                lost_count += 1

        # Index all available found items
        found_items = await self.found_repo.list_all(
            limit=10000, status=FoundItemStatus.AVAILABLE
        )
        for item in found_items:
            if item.text_embedding:
                found_items_index.add(str(item.id), item.text_embedding)
                found_count += 1

        logger.info(
            f"FAISS index rebuilt: {lost_count} lost, {found_count} found items"
        )
        return {"lost_indexed": lost_count, "found_indexed": found_count}

    # ─── Helpers ───────────────────────────────────────────────────────────────

    def _item_to_dict(self, item, item_type: str) -> dict:
        """Convert SQLAlchemy model to dict for match engine."""
        base = {
            "title": item.title,
            "description": item.description,
            "category": str(item.category),
            "brand": item.brand,
            "model": item.model,
            "color": item.color,
            "size": item.size,
            "distinctive_features": item.distinctive_features,
            "subcategory": item.subcategory,
            "text_embedding": item.text_embedding,
            "latitude": float(item.latitude) if item.latitude else None,
            "longitude": float(item.longitude) if item.longitude else None,
        }
        if item_type == "lost":
            base["lost_date"] = item.lost_date
            base["lost_division"] = item.lost_division
            base["lost_district"] = item.lost_district
        else:
            base["found_date"] = item.found_date
            base["found_division"] = item.found_division
            base["found_district"] = item.found_district
        return base
