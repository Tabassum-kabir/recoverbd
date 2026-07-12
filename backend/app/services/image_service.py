# backend/app/services/image_service.py
import uuid
import io
from typing import Optional
from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession

import cloudinary
import cloudinary.uploader
from PIL import Image as PILImage

from app.config import settings
from app.models.image import Image, ImageType
from app.core.exceptions import ValidationException, NotFoundException, ForbiddenException


# Configure Cloudinary
cloudinary.config(
    cloud_name=settings.CLOUDINARY_CLOUD_NAME,
    api_key=settings.CLOUDINARY_API_KEY,
    api_secret=settings.CLOUDINARY_API_SECRET,
    secure=True,
)

# ─── Constants ─────────────────────────────────────────────────────────────────
MAX_FILE_SIZE_MB = 10
MAX_FILE_SIZE_BYTES = MAX_FILE_SIZE_MB * 1024 * 1024
ALLOWED_CONTENT_TYPES = {"image/jpeg", "image/png", "image/webp", "image/jpg"}
MAX_IMAGES_PER_ITEM = 5


class ImageService:
    def __init__(self, db: AsyncSession):
        self.db = db

    # ─── Validation ────────────────────────────────────────────────────────────

    def validate_image(self, content: bytes, content_type: str) -> None:
        """Validate image size and format before upload."""
        if content_type not in ALLOWED_CONTENT_TYPES:
            raise ValidationException(
                f"Invalid file type '{content_type}'. "
                f"Allowed: {', '.join(ALLOWED_CONTENT_TYPES)}"
            )
        if len(content) > MAX_FILE_SIZE_BYTES:
            raise ValidationException(
                f"File too large. Maximum size is {MAX_FILE_SIZE_MB}MB"
            )
        # Verify it's actually a valid image
        try:
            img = PILImage.open(io.BytesIO(content))
            img.verify()
        except Exception:
            raise ValidationException("Invalid or corrupted image file")

    def get_image_dimensions(self, content: bytes) -> tuple[int, int]:
        """Return (width, height) of image."""
        try:
            img = PILImage.open(io.BytesIO(content))
            return img.size
        except Exception:
            return (0, 0)

    # ─── Cloudinary Upload ─────────────────────────────────────────────────────

    async def upload_image(
        self,
        content: bytes,
        content_type: str,
        item_id: uuid.UUID,
        item_type: str,
        uploaded_by: uuid.UUID,
        original_filename: str = "image",
        is_primary: bool = False,
        sort_order: int = 0,
    ) -> Image:
        """
        Validate, upload to Cloudinary, and persist image record.

        Args:
            content: Raw image bytes.
            content_type: MIME type (e.g. image/jpeg).
            item_id: UUID of the lost/found item this image belongs to.
            item_type: 'lost' or 'found'.
            uploaded_by: UUID of the uploading user.
            original_filename: Original file name from upload.
            is_primary: Whether this is the primary display image.
            sort_order: Display order index.

        Returns:
            Persisted Image model instance.
        """
        # Validate
        self.validate_image(content, content_type)

        # Check image count limit
        existing_count = await self._count_images(item_id, item_type)
        if existing_count >= MAX_IMAGES_PER_ITEM:
            raise ValidationException(
                f"Maximum {MAX_IMAGES_PER_ITEM} images allowed per item"
            )

        # Get dimensions
        width, height = self.get_image_dimensions(content)

        # Build Cloudinary folder path
        folder = f"recoverbd/{item_type}_items/{item_id}"
        public_id = f"{folder}/{uuid.uuid4()}"

        # Upload to Cloudinary
        try:
            result = cloudinary.uploader.upload(
                content,
                public_id=public_id,
                folder=None,  # already in public_id
                resource_type="image",
                overwrite=False,
                transformation=[
                    {"quality": "auto:good"},
                    {"fetch_format": "auto"},
                ],
                eager=[
                    {"width": 400, "height": 400, "crop": "fill", "quality": "auto"},
                ],
                eager_async=False,
            )
        except Exception as exc:
            logger.error(f"Cloudinary upload failed: {exc}")
            raise ValidationException(f"Image upload failed: {str(exc)}")

        # Extract thumbnail URL
        thumbnail_url = None
        if result.get("eager"):
            thumbnail_url = result["eager"][0].get("secure_url")

        # If this is primary, unset other primaries
        if is_primary:
            await self._unset_primary(item_id, item_type)

        # Persist to DB
        image = Image(
            item_id=item_id,
            item_type=item_type,
            uploaded_by=uploaded_by,
            cloudinary_public_id=result["public_id"],
            url=result["url"],
            secure_url=result["secure_url"],
            thumbnail_url=thumbnail_url,
            original_filename=original_filename,
            file_size=len(content),
            width=width,
            height=height,
            format=result.get("format"),
            is_primary=is_primary,
            sort_order=sort_order,
        )
        self.db.add(image)
        await self.db.flush()
        await self.db.refresh(image)

        logger.info(
            f"Image uploaded: {image.id} | "
            f"item={item_id} type={item_type} | "
            f"cloudinary={result['public_id']}"
        )
        return image

    async def delete_image(
        self,
        image_id: uuid.UUID,
        user_id: uuid.UUID,
        is_admin: bool = False,
    ) -> None:
        """Delete image from Cloudinary and database."""
        image = await self._get_by_id(image_id)
        if not image:
            raise NotFoundException("Image not found")
        if not is_admin and image.uploaded_by != user_id:
            raise ForbiddenException("You did not upload this image")

        # Delete from Cloudinary
        try:
            cloudinary.uploader.destroy(image.cloudinary_public_id)
            logger.info(f"Cloudinary image deleted: {image.cloudinary_public_id}")
        except Exception as exc:
            logger.warning(f"Cloudinary delete failed (continuing): {exc}")

        # Delete from DB
        await self.db.delete(image)
        logger.info(f"Image record deleted: {image_id}")

    async def get_item_images(
        self, item_id: uuid.UUID, item_type: str
    ) -> list[Image]:
        """Get all images for a lost or found item."""
        from sqlalchemy import select, and_
        result = await self.db.execute(
            select(Image)
            .where(
                and_(
                    Image.item_id == item_id,
                    Image.item_type == item_type,
                )
            )
            .order_by(Image.sort_order.asc(), Image.created_at.asc())
        )
        return list(result.scalars().all())

    async def set_primary(
        self, image_id: uuid.UUID, user_id: uuid.UUID
    ) -> Image:
        """Set an image as the primary image for its item."""
        image = await self._get_by_id(image_id)
        if not image:
            raise NotFoundException("Image not found")
        if image.uploaded_by != user_id:
            raise ForbiddenException("You did not upload this image")

        await self._unset_primary(image.item_id, image.item_type)

        from sqlalchemy import update
        await self.db.execute(
            update(Image).where(Image.id == image_id).values(is_primary=True)
        )
        image.is_primary = True
        return image

    # ─── Private Helpers ───────────────────────────────────────────────────────

    async def _get_by_id(self, image_id: uuid.UUID) -> Optional[Image]:
        from sqlalchemy import select
        result = await self.db.execute(
            select(Image).where(Image.id == image_id)
        )
        return result.scalar_one_or_none()

    async def _count_images(self, item_id: uuid.UUID, item_type: str) -> int:
        from sqlalchemy import select, func, and_
        result = await self.db.execute(
            select(func.count(Image.id)).where(
                and_(Image.item_id == item_id, Image.item_type == item_type)
            )
        )
        return result.scalar_one()

    async def _unset_primary(self, item_id: uuid.UUID, item_type: str) -> None:
        from sqlalchemy import update, and_
        await self.db.execute(
            update(Image)
            .where(
                and_(
                    Image.item_id == item_id,
                    Image.item_type == item_type,
                    Image.is_primary == True,  # noqa: E712
                )
            )
            .values(is_primary=False)
        )

    # ─── Cloudinary URL Helpers ────────────────────────────────────────────────

    @staticmethod
    def get_optimized_url(
        public_id: str,
        width: int = 800,
        height: int = 600,
        crop: str = "fill",
    ) -> str:
        """Generate a Cloudinary transformation URL."""
        return cloudinary.CloudinaryImage(public_id).build_url(
            width=width,
            height=height,
            crop=crop,
            quality="auto",
            fetch_format="auto",
        )
