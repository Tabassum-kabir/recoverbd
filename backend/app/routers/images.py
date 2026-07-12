# backend/app/routers/images.py
import uuid
from typing import Literal
from fastapi import APIRouter, UploadFile, File, Query, status
from app.core.dependencies import DBSession, TokenPayload
from app.core.exceptions import (
    http_not_found, http_forbidden, http_bad_request
)
from app.services.image_service import ImageService
from app.schemas.image import ImageResponse, ImageListResponse
from app.schemas.user import MessageResponse

router = APIRouter()


@router.post(
    "/upload/{item_type}/{item_id}",
    response_model=ImageResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Upload image for a lost or found item",
)
async def upload_image(
    item_type: Literal["lost", "found"],
    item_id: uuid.UUID,
    payload: TokenPayload,
    db: DBSession,
    file: UploadFile = File(...),
    is_primary: bool = Query(False),
    sort_order: int = Query(0, ge=0),
):
    """
    Upload an image for a lost or found item.
    - Max file size: 10MB
    - Allowed formats: JPEG, PNG, WebP
    - Max 5 images per item
    """
    from app.core.exceptions import ValidationException
    try:
        user_id = uuid.UUID(payload["sub"])
        content = await file.read()
        content_type = file.content_type or "image/jpeg"

        service = ImageService(db)
        image = await service.upload_image(
            content=content,
            content_type=content_type,
            item_id=item_id,
            item_type=item_type,
            uploaded_by=user_id,
            original_filename=file.filename or "image",
            is_primary=is_primary,
            sort_order=sort_order,
        )
        return ImageResponse.model_validate(image)
    except ValidationException as e:
        raise http_bad_request(e.message)


@router.get(
    "/{item_type}/{item_id}",
    response_model=ImageListResponse,
    summary="Get all images for an item",
)
async def get_item_images(
    item_type: Literal["lost", "found"],
    item_id: uuid.UUID,
    db: DBSession,
):
    """Get all images associated with a lost or found item."""
    service = ImageService(db)
    images = await service.get_item_images(item_id, item_type)
    return ImageListResponse(
        images=[ImageResponse.model_validate(img) for img in images],
        total=len(images),
    )


@router.delete(
    "/{image_id}",
    response_model=MessageResponse,
    summary="Delete an image",
)
async def delete_image(
    image_id: uuid.UUID,
    payload: TokenPayload,
    db: DBSession,
):
    """Delete an image from Cloudinary and the database."""
    from app.core.exceptions import NotFoundException, ForbiddenException
    try:
        user_id = uuid.UUID(payload["sub"])
        is_admin = payload.get("role") == "admin"
        service = ImageService(db)
        await service.delete_image(image_id, user_id, is_admin=is_admin)
        return MessageResponse(message="Image deleted successfully")
    except NotFoundException as e:
        raise http_not_found(e.message)
    except ForbiddenException as e:
        raise http_forbidden(e.message)


@router.post(
    "/{image_id}/set-primary",
    response_model=ImageResponse,
    summary="Set image as primary",
)
async def set_primary_image(
    image_id: uuid.UUID,
    payload: TokenPayload,
    db: DBSession,
):
    """Set an image as the primary display image for its item."""
    from app.core.exceptions import NotFoundException, ForbiddenException
    try:
        user_id = uuid.UUID(payload["sub"])
        service = ImageService(db)
        image = await service.set_primary(image_id, user_id)
        return ImageResponse.model_validate(image)
    except NotFoundException as e:
        raise http_not_found(e.message)
    except ForbiddenException as e:
        raise http_forbidden(e.message)
