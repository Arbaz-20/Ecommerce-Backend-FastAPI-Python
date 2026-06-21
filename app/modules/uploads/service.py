import os
import uuid
from fastapi import UploadFile

from app.core.config import settings
from app.core.exceptions import ValidationError

ALLOWED_EXTS = {".jpg", ".jpeg", ".png", ".webp"}
MAGIC_BYTES = {
    b"\xff\xd8\xff": "jpg",
    b"\x89PNG\r\n\x1a\n": "png",
    b"RIFF": "webp",
}


def _sniff(data: bytes) -> str | None:
    for sig, kind in MAGIC_BYTES.items():
        if data.startswith(sig):
            return kind
    return None


class UploadService:
    def __init__(self):
        self.dir = os.path.join(settings.UPLOAD_DIR, "products")
        os.makedirs(self.dir, exist_ok=True)

    async def save_image(self, file: UploadFile) -> str:
        ext = os.path.splitext(file.filename or "")[1].lower()
        if ext not in ALLOWED_EXTS:
            raise ValidationError(f"Unsupported file extension: {ext}")

        data = await file.read()
        max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
        if len(data) > max_bytes:
            raise ValidationError(f"File exceeds {settings.MAX_UPLOAD_SIZE_MB} MB")
        if not _sniff(data):
            raise ValidationError("File does not appear to be a valid image")

        name = f"{uuid.uuid4().hex}{ext}"
        path = os.path.join(self.dir, name)
        with open(path, "wb") as fh:
            fh.write(data)
        return f"/static/products/{name}"
