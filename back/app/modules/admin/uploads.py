import uuid
from pathlib import Path

from fastapi import UploadFile

from app.core.config import settings
from app.core.exceptions import BadRequestError
from app.modules.admin.schemas import UploadRead

ALLOWED_CONTENT_TYPES = {
    "image/png": ".png",
    "image/jpeg": ".jpg",
    "image/webp": ".webp",
    "image/gif": ".gif",
}


def media_root() -> Path:
    root = Path(settings.media_root)
    root.mkdir(parents=True, exist_ok=True)
    return root


async def save_image(file: UploadFile) -> UploadRead:
    content_type = (file.content_type or "").lower()
    extension = ALLOWED_CONTENT_TYPES.get(content_type)
    if extension is None:
        raise BadRequestError(
            "Unsupported image type",
            code="INVALID_IMAGE_TYPE",
            details={"allowed": sorted(ALLOWED_CONTENT_TYPES)},
        )

    content = await file.read(settings.max_upload_size_bytes + 1)
    if not content:
        raise BadRequestError("Image file is empty", code="EMPTY_FILE")
    if len(content) > settings.max_upload_size_bytes:
        raise BadRequestError(
            "Image file is too large",
            code="FILE_TOO_LARGE",
            details={"max_bytes": settings.max_upload_size_bytes},
        )

    filename = f"{uuid.uuid4().hex}{extension}"
    (media_root() / filename).write_bytes(content)
    url = f"{settings.media_url_prefix.rstrip('/')}/{filename}"
    return UploadRead(
        url=url,
        filename=filename,
        content_type=content_type,
        size=len(content),
    )
