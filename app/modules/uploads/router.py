from fastapi import APIRouter, Depends, UploadFile, status
from pydantic import BaseModel

from app.core.deps import require_admin
from app.modules.uploads.service import UploadService

router = APIRouter(
    prefix="/uploads", tags=["uploads"],
    dependencies=[Depends(require_admin)],
)


class UploadResponse(BaseModel):
    url: str


@router.post("/images", response_model=UploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_image(file: UploadFile):
    url = await UploadService().save_image(file)
    return UploadResponse(url=url)
