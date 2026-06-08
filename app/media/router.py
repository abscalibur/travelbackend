import re
import uuid

from fastapi import APIRouter, Depends

from app.auth.dependencies import get_current_user
from app.core.config import settings
from app.media.schemas import UploadUrlRequest, UploadUrlResponse
from app.users.models import User

router = APIRouter(prefix="/media", tags=["media"])


def clean_file_name(file_name: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9._-]+", "-", file_name).strip("-")
    return cleaned or "poster.jpg"


@router.post("/upload-url", response_model=UploadUrlResponse)
async def create_upload_url(
    payload: UploadUrlRequest,
    _: User = Depends(get_current_user),
) -> UploadUrlResponse:
    storage_key = f"posters/{uuid.uuid4()}/{clean_file_name(payload.file_name)}"
    base_upload = settings.storage_endpoint_url.rstrip("/")
    base_public = settings.storage_public_base_url.rstrip("/")
    return UploadUrlResponse(
        upload_url=f"{base_upload}/{storage_key}",
        file_url=f"{base_public}/{storage_key}",
        storage_key=storage_key,
    )
