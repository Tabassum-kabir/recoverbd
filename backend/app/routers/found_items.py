# backend/app/routers/found_items.py
import uuid
from typing import Optional
from fastapi import APIRouter, Query, status, BackgroundTasks
from loguru import logger
from app.core.dependencies import DBSession, TokenPayload
from app.core.exceptions import http_not_found, http_forbidden, http_bad_request
from app.services.found_item_service import FoundItemService
from app.schemas.found_item import (
    FoundItemCreateRequest, FoundItemUpdateRequest,
    FoundItemResponse, FoundItemListResponse,
)
from app.models.lost_item import ItemCategory
from app.models.found_item import FoundItemStatus
from app.schemas.user import MessageResponse

router = APIRouter()


async def _auto_match_found_item(found_item_id: uuid.UUID) -> None:
    """Background task: run AI matching for a newly reported found item.

    Opens its own DB session (the request session is closed by the time this
    runs) and lets AIService create matches and email the likely owners of any
    lost items that match above the confidence threshold.
    """
    from app.database import AsyncSessionLocal
    from app.services.ai_service import AIService

    try:
        async with AsyncSessionLocal() as db:
            found_service = FoundItemService(db)
            item = await found_service.get_by_id(found_item_id)
            ai_service = AIService(db)
            matches = await ai_service.find_matches_for_found_item(item)
            await db.commit()
            logger.info(
                f"Auto-match for found item {found_item_id} created "
                f"{len(matches)} match(es)."
            )
    except Exception as exc:
        logger.error(f"Auto-match failed for found item {found_item_id}: {exc}")


@router.post(
    "/",
    response_model=FoundItemResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Report a found item",
)
async def create_found_item(
    data: FoundItemCreateRequest,
    payload: TokenPayload,
    db: DBSession,
    background_tasks: BackgroundTasks,
):
    user_id = uuid.UUID(payload["sub"])
    service = FoundItemService(db)
    item = await service.create(user_id, data.model_dump())
    # Kick off AI matching in the background so owners of matching lost items
    # get notified by email without blocking the response.
    background_tasks.add_task(_auto_match_found_item, item.id)
    return FoundItemResponse.model_validate(item)


@router.get(
    "/",
    response_model=FoundItemListResponse,
    summary="List found items",
)
async def list_found_items(
    db: DBSession,
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    category: Optional[ItemCategory] = None,
    status: Optional[FoundItemStatus] = None,
    division: Optional[str] = None,
    district: Optional[str] = None,
    keyword: Optional[str] = None,
):
    service = FoundItemService(db)
    items = await service.list_items(
        skip=skip, limit=limit, category=category,
        status=status, division=division,
        district=district, keyword=keyword,
    )
    from app.repositories.found_item_repository import FoundItemRepository
    total = await FoundItemRepository(db).count(status=status, category=category)
    return FoundItemListResponse(
        items=[FoundItemResponse.model_validate(i) for i in items],
        total=total, skip=skip, limit=limit,
    )


@router.get(
    "/my",
    response_model=FoundItemListResponse,
    summary="Get my found items",
)
async def get_my_found_items(
    payload: TokenPayload,
    db: DBSession,
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
):
    user_id = uuid.UUID(payload["sub"])
    service = FoundItemService(db)
    items = await service.get_user_items(user_id, skip, limit)
    return FoundItemListResponse(
        items=[FoundItemResponse.model_validate(i) for i in items],
        total=len(items), skip=skip, limit=limit,
    )


@router.get(
    "/{item_id}",
    response_model=FoundItemResponse,
    summary="Get found item detail",
)
async def get_found_item(item_id: uuid.UUID, db: DBSession):
    from app.core.exceptions import NotFoundException
    try:
        service = FoundItemService(db)
        item = await service.get_by_id(item_id, increment_view=True)
        return FoundItemResponse.model_validate(item)
    except NotFoundException as e:
        raise http_not_found(e.message)


@router.patch(
    "/{item_id}",
    response_model=FoundItemResponse,
    summary="Update found item",
)
async def update_found_item(
    item_id: uuid.UUID,
    data: FoundItemUpdateRequest,
    payload: TokenPayload,
    db: DBSession,
):
    from app.core.exceptions import NotFoundException, ForbiddenException, ValidationException
    try:
        user_id = uuid.UUID(payload["sub"])
        is_admin = payload.get("role") == "admin"
        service = FoundItemService(db)
        item = await service.update(
            item_id, user_id,
            data.model_dump(exclude_none=True),
            is_admin=is_admin,
        )
        return FoundItemResponse.model_validate(item)
    except NotFoundException as e:
        raise http_not_found(e.message)
    except ForbiddenException as e:
        raise http_forbidden(e.message)
    except ValidationException as e:
        raise http_bad_request(e.message)
