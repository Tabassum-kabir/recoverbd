# backend/app/routers/search.py
import uuid
from typing import Optional
from fastapi import APIRouter, Query, BackgroundTasks
from loguru import logger

from app.core.dependencies import DBSession, TokenPayload
from app.core.exceptions import http_not_found, http_bad_request
from app.services.ai_service import AIService
from app.services.lost_item_service import LostItemService
from app.services.found_item_service import FoundItemService
from app.schemas.lost_item import LostItemResponse
from app.schemas.found_item import FoundItemResponse
from app.schemas.match import MatchResponse
from app.models.lost_item import ItemCategory
from app.routers.matches import _serialize_matches

router = APIRouter()


@router.get("/semantic", summary="Semantic search across all items")
async def semantic_search(
    db: DBSession,
    q: str = Query(..., min_length=3, description="Natural language search query"),
    item_type: str = Query("both", pattern="^(lost|found|both)$"),
    top_k: int = Query(10, ge=1, le=50),
):
    """
    Search items using AI semantic similarity.
    Understands meaning, not just keywords.
    Example: searching 'mobile device' will match 'iPhone', 'Samsung phone', etc.
    """
    ai_service = AIService(db)
    results = {"query": q, "lost_items": [], "found_items": []}

    if item_type in ["lost", "both"]:
        lost_results = await ai_service.semantic_search_lost_items(q, top_k)
        lost_service = LostItemService(db)
        for item_id, score in lost_results:
            try:
                item = await lost_service.get_by_id(item_id)
                item_dict = LostItemResponse.model_validate(item).model_dump()
                item_dict["semantic_score"] = score
                results["lost_items"].append(item_dict)
            except Exception:
                continue

    if item_type in ["found", "both"]:
        found_results = await ai_service.semantic_search_found_items(q, top_k)
        found_service = FoundItemService(db)
        for item_id, score in found_results:
            try:
                item = await found_service.get_by_id(item_id)
                item_dict = FoundItemResponse.model_validate(item).model_dump()
                item_dict["semantic_score"] = score
                results["found_items"].append(item_dict)
            except Exception:
                continue

    return results


@router.post(
    "/match-lost-item/{lost_item_id}",
    summary="Run AI matching for a lost item",
)
async def run_match_for_lost_item(
    lost_item_id: uuid.UUID,
    background_tasks: BackgroundTasks,
    payload: TokenPayload,
    db: DBSession,
):
    """
    Trigger AI matching engine for a specific lost item.
    Searches all active found items and creates match records.
    Returns immediately - matching runs in background.
    """
    from app.core.exceptions import NotFoundException
    try:
        lost_service = LostItemService(db)
        item = await lost_service.get_by_id(lost_item_id)

        user_id = uuid.UUID(payload["sub"])
        is_admin = payload.get("role") == "admin"

        if not is_admin and item.user_id != user_id:
            raise http_bad_request("You do not own this item")

        # Run matching
        ai_service = AIService(db)
        matches = await ai_service.find_matches_for_lost_item(item)

        return {
            "message": f"AI matching complete. Found {len(matches)} potential matches.",
            "matches_created": len(matches),
            "lost_item_id": str(lost_item_id),
            "matches": [m.model_dump() for m in await _serialize_matches(db, matches)],
        }
    except NotFoundException as e:
        raise http_not_found(e.message)


@router.post(
    "/match-found-item/{found_item_id}",
    summary="Run AI matching for a found item",
)
async def run_match_for_found_item(
    found_item_id: uuid.UUID,
    payload: TokenPayload,
    db: DBSession,
):
    """
    Trigger AI matching engine for a specific found item.
    Searches all active lost items and creates match records.
    """
    from app.core.exceptions import NotFoundException
    try:
        found_service = FoundItemService(db)
        item = await found_service.get_by_id(found_item_id)

        ai_service = AIService(db)
        matches = await ai_service.find_matches_for_found_item(item)

        return {
            "message": f"AI matching complete. Found {len(matches)} potential matches.",
            "matches_created": len(matches),
            "found_item_id": str(found_item_id),
            "matches": [m.model_dump() for m in await _serialize_matches(db, matches)],
        }
    except NotFoundException as e:
        raise http_not_found(e.message)


@router.post(
    "/rebuild-index",
    summary="Rebuild FAISS search index (admin)",
)
async def rebuild_index(payload: TokenPayload, db: DBSession):
    """Rebuild the FAISS vector index from all database items. Admin only."""
    if payload.get("role") != "admin":
        from app.core.exceptions import http_forbidden
        raise http_forbidden("Admin access required")

    ai_service = AIService(db)
    result = await ai_service.rebuild_faiss_index()
    return {"message": "FAISS index rebuilt successfully", **result}


@router.get(
    "/score",
    summary="Compute match score between two items",
)
async def compute_score(
    lost_item_id: uuid.UUID,
    found_item_id: uuid.UUID,
    payload: TokenPayload,
    db: DBSession,
):
    """
    Compute and return the detailed AI match score between
    a specific lost item and found item pair.
    """
    from app.core.exceptions import NotFoundException
    from app.ai.match_engine import match_engine
    try:
        lost_service = LostItemService(db)
        found_service = FoundItemService(db)
        ai_service = AIService(db)

        lost_item = await lost_service.get_by_id(lost_item_id)
        found_item = await found_service.get_by_id(found_item_id)

        lost_dict = ai_service._item_to_dict(lost_item, "lost")
        found_dict = ai_service._item_to_dict(found_item, "found")

        lost_img_embs = await ai_service.get_item_image_embeddings(lost_item_id, "lost")
        found_img_embs = await ai_service.get_item_image_embeddings(found_item_id, "found")

        scores = await match_engine.compute_match_score(
            lost_dict, found_dict,
            lost_img_embs or None,
            found_img_embs or None,
        )

        return {
            "lost_item_id": str(lost_item_id),
            "found_item_id": str(found_item_id),
            "confidence_score": scores.confidence,
            "scores": scores.to_dict(),
            "explanation": scores.explanation,
            "reasoning": scores.reasoning,
        }
    except NotFoundException as e:
        raise http_not_found(e.message)
