# backend/app/routers/lost_items.py
import uuid
from typing import Optional
from fastapi import APIRouter, Query, status
from app.core.dependencies import DBSession, TokenPayload
from app.core.exceptions import (
    http_not_found, http_forbidden, http_bad_request
)
from app.services.lost_item_service import LostItemService
from app.schemas.lost_item import (
    LostItemCreateRequest, LostItemUpdateRequest,
    LostItemResponse, LostItemListResponse,
)
from app.models.lost_item import ItemCategory, ItemStatus
from app.schemas.user import MessageResponse

router = APIRouter()


@router.post(
    "/",
    response_model=LostItemResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Report a lost item",
)
async def create_lost_item(
    data: LostItemCreateRequest, payload: TokenPayload, db: DBSession
):
    user_id = uuid.UUID(payload["sub"])
    service = LostItemService(db)
    item = await service.create(user_id, data.model_dump())
    return LostItemResponse.model_validate(item)


@router.get(
    "/",
    response_model=LostItemListResponse,
    summary="List lost items",
)
async def list_lost_items(
    db: DBSession,
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    category: Optional[ItemCategory] = None,
    status: Optional[ItemStatus] = None,
    division: Optional[str] = None,
    district: Optional[str] = None,
    keyword: Optional[str] = None,
):
    service = LostItemService(db)
    items = await service.list_items(
        skip=skip, limit=limit, category=category,
        status=status, division=division,
        district=district, keyword=keyword,
    )
    from app.repositories.lost_item_repository import LostItemRepository
    total = await LostItemRepository(db).count(status=status, category=category)
    return LostItemListResponse(
        items=[LostItemResponse.model_validate(i) for i in items],
        total=total, skip=skip, limit=limit,
    )


@router.get(
    "/my",
    response_model=LostItemListResponse,
    summary="Get my lost items",
)
async def get_my_lost_items(
    payload: TokenPayload,
    db: DBSession,
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    status: Optional[ItemStatus] = None,
):
    user_id = uuid.UUID(payload["sub"])
    service = LostItemService(db)
    items = await service.get_user_items(user_id, skip, limit, status)
    return LostItemListResponse(
        items=[LostItemResponse.model_validate(i) for i in items],
        total=len(items), skip=skip, limit=limit,
    )


@router.get(
    "/{item_id}",
    response_model=LostItemResponse,
    summary="Get lost item detail",
)
async def get_lost_item(item_id: uuid.UUID, db: DBSession):
    from app.core.exceptions import NotFoundException
    try:
        service = LostItemService(db)
        item = await service.get_by_id(item_id, increment_view=True)
        return LostItemResponse.model_validate(item)
    except NotFoundException as e:
        raise http_not_found(e.message)


@router.patch(
    "/{item_id}",
    response_model=LostItemResponse,
    summary="Update lost item",
)
async def update_lost_item(
    item_id: uuid.UUID,
    data: LostItemUpdateRequest,
    payload: TokenPayload,
    db: DBSession,
):
    from app.core.exceptions import NotFoundException, ForbiddenException, ValidationException
    try:
        user_id = uuid.UUID(payload["sub"])
        is_admin = payload.get("role") == "admin"
        service = LostItemService(db)
        item = await service.update(
            item_id, user_id,
            data.model_dump(exclude_none=True),
            is_admin=is_admin,
        )
        return LostItemResponse.model_validate(item)
    except NotFoundException as e:
        raise http_not_found(e.message)
    except ForbiddenException as e:
        raise http_forbidden(e.message)
    except ValidationException as e:
        raise http_bad_request(e.message)


@router.delete(
    "/{item_id}",
    response_model=MessageResponse,
    summary="Delete lost item",
)
async def delete_lost_item(
    item_id: uuid.UUID, payload: TokenPayload, db: DBSession
):
    from app.core.exceptions import NotFoundException, ForbiddenException
    try:
        user_id = uuid.UUID(payload["sub"])
        is_admin = payload.get("role") == "admin"
        service = LostItemService(db)
        await service.delete(item_id, user_id, is_admin=is_admin)
        return MessageResponse(message="Lost item deleted successfully")
    except NotFoundException as e:
        raise http_not_found(e.message)
    except ForbiddenException as e:
        raise http_forbidden(e.message)


@router.post(
    "/{item_id}/recover",
    response_model=LostItemResponse,
    summary="Mark item as recovered",
)
async def mark_recovered(
    item_id: uuid.UUID, payload: TokenPayload, db: DBSession
):
    from app.core.exceptions import NotFoundException, ForbiddenException
    try:
        user_id = uuid.UUID(payload["sub"])
        service = LostItemService(db)
        item = await service.mark_recovered(item_id, user_id)
        return LostItemResponse.model_validate(item)
    except NotFoundException as e:
        raise http_not_found(e.message)
    except ForbiddenException as e:
        raise http_forbidden(e.message)
