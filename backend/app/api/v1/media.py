"""Media retrieval endpoint (/api/v1/media)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from ...core.config import get_settings
from ...core.database import get_db
from ...models import IssueMedia

router = APIRouter(prefix="/media", tags=["Media"])


@router.get("/{media_id}")
def get_media_file(media_id: str, db: Session = Depends(get_db)):
    media = db.get(IssueMedia, media_id)
    if not media:
        raise HTTPException(status_code=404, detail="Media not found")
    file_path = get_settings().upload_path / media.storage_key
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="Media file missing from storage")
    return FileResponse(path=file_path, media_type=media.mime_type, filename=media.original_filename)

