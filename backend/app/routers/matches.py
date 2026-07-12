# backend/app/routers/matches.py
import uuid
from fastapi import APIRouter, status
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.core.dependencies import DBSession, TokenPayload
from app.core.exceptions import http_not_found, http_forbidden, http_conflict
from app.models.lost_item import LostItem
from app.models.found_item import FoundItem
from app.models.image import Image
from app.repositories.match_repository import MatchRepository
from app.schemas.match import MatchResponse, MatchListResponse, MatchItemSummary
from app.services.match_service import MatchService

router = APIRouter()


def _enum_value(value) -> str:
    return value.value if hasattr(value, "value") else str(value) if value else ""


def _item_summary_from_lost(item: LostItem, image_url: str | None) -> MatchItemSummary:
    return MatchItemSummary(
        id=item.id,
        title=item.title,
        category=_enum_value(item.category),
        brand=item.brand,
        color=item.color,
        location=item.lost_district or item.lost_division or item.lost_location or "",
        date=item.lost_date,
        image_url=image_url,
        status=_enum_value(item.status),
    )


def _item_summary_from_found(item: FoundItem, image_url: str | None) -> MatchItemSummary:
    return MatchItemSummary(
        id=item.id,
        title=item.title,
        category=_enum_value(item.category),
        brand=item.brand,
        color=item.color,
        location=item.found_district or item.found_division or item.found_location or "",
        date=item.found_date,
        image_url=image_url,
        status=_enum_value(item.status),
    )


async def _serialize_match(db, match) -> MatchResponse:
    """Convert a Match ORM object to MatchResponse with nested item summaries."""
    # Always fetch items via async db.get to avoid sync lazy-load on the
    # relationship attribute access (which would raise MissingGreenlet).
    lost_item = await db.get(LostItem, match.lost_item_id)
    found_item = await db.get(FoundItem, match.found_item_id)

    # Fetch primary images for both items in a single query.
    item_ids = [match.lost_item_id, match.found_item_id]
    item_types = ["lost", "found"]

    image_url_by_item: dict = {}
    if item_ids:
        img_rows = await db.execute(
            select(Image)
            .where(Image.item_id.in_(item_ids), Image.item_type.in_(item_types))
            .order_by(Image.is_primary.desc(), Image.created_at.asc())
        )
        for img in img_rows.scalars().all():
            # Keep only the first (primary, then earliest) per item.
            image_url_by_item.setdefault(img.item_id, img.url)

    # Build MatchResponse from explicit fields (avoid Pydantic walking ORM
    # relationships, which would trigger sync lazy loads).
    resp = MatchResponse(
        id=match.id,
        lost_item_id=match.lost_item_id,
        found_item_id=match.found_item_id,
        confidence_score=float(match.confidence_score),
        text_similarity=float(match.text_similarity),
        image_similarity=float(match.image_similarity),
        location_similarity=float(match.location_similarity),
        date_similarity=float(match.date_similarity),
        category_similarity=float(match.category_similarity),
        attribute_similarity=float(match.attribute_similarity),
        status=match.status,
        match_explanation=match.match_explanation,
        ai_reasoning=match.ai_reasoning,
        is_auto_generated=match.is_auto_generated,
        created_at=match.created_at,
        lost_item=(
            _item_summary_from_lost(
                lost_item, image_url_by_item.get(match.lost_item_id)
            )
            if lost_item is not None
            else None
        ),
        found_item=(
            _item_summary_from_found(
                found_item, image_url_by_item.get(match.found_item_id)
            )
            if found_item is not None
            else None
        ),
    )
    return resp


async def _serialize_matches(db, matches) -> list[MatchResponse]:
    return [await _serialize_match(db, m) for m in matches]


@router.get(
    "/my",
    response_model=MatchListResponse,
    summary="Get matches for my lost items",
)
async def get_my_matches(payload: TokenPayload, db: DBSession):
    user_id = uuid.UUID(payload["sub"])
    repo = MatchRepository(db)
    matches = await repo.get_top_matches_for_user(user_id, 50)
    serialized = await _serialize_matches(db, matches)
    return MatchListResponse(matches=serialized, total=len(serialized))


@router.get(
    "/lost-item/{lost_item_id}",
    response_model=MatchListResponse,
    summary="Get matches for a specific lost item",
)
async def get_matches_for_lost_item(
    lost_item_id: uuid.UUID, payload: TokenPayload, db: DBSession
):
    from app.core.exceptions import NotFoundException, ForbiddenException
    try:
        user_id = uuid.UUID(payload["sub"])
        service = MatchService(db)
        matches = await service.get_matches_for_lost_item(lost_item_id, user_id)
        serialized = await _serialize_matches(db, matches)
        return MatchListResponse(matches=serialized, total=len(serialized))
    except NotFoundException as e:
        raise http_not_found(e.message)
    except ForbiddenException as e:
        raise http_forbidden(e.message)


@router.get(
    "/{match_id}",
    response_model=MatchResponse,
    summary="Get match detail",
)
async def get_match(match_id: uuid.UUID, payload: TokenPayload, db: DBSession):
    from app.core.exceptions import NotFoundException
    try:
        repo = MatchRepository(db)
        match = await repo.get_by_id(match_id)
        if not match:
            raise NotFoundException(f"Match {match_id} not found")
        return await _serialize_match(db, match)
    except NotFoundException as e:
        raise http_not_found(e.message)


@router.post(
    "/{match_id}/confirm",
    response_model=MatchResponse,
    summary="Confirm a match (admin)",
)
async def confirm_match(
    match_id: uuid.UUID, payload: TokenPayload, db: DBSession
):
    from app.core.exceptions import NotFoundException
    if payload.get("role") != "admin":
        from app.core.exceptions import http_forbidden
        raise http_forbidden("Admin access required")
    try:
        reviewer_id = uuid.UUID(payload["sub"])
        service = MatchService(db)
        match = await service.confirm_match(match_id, reviewer_id)
        return await _serialize_match(db, match)
    except NotFoundException as e:
        raise http_not_found(e.message)


@router.post(
    "/{match_id}/reject",
    response_model=MatchResponse,
    summary="Reject a match (admin)",
)
async def reject_match(
    match_id: uuid.UUID, payload: TokenPayload, db: DBSession
):
    from app.core.exceptions import NotFoundException
    if payload.get("role") != "admin":
        from app.core.exceptions import http_forbidden
        raise http_forbidden("Admin access required")
    try:
        reviewer_id = uuid.UUID(payload["sub"])
        service = MatchService(db)
        match = await service.reject_match(match_id, reviewer_id)
        return await _serialize_match(db, match)
    except NotFoundException as e:
        raise http_not_found(e.message)
