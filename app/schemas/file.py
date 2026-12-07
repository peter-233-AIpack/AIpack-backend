from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.core.enums import FileVisibility


class FileItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    file_id: int
    user_id: int
    visibility: FileVisibility
    file_name: str
    object_key: str
    file_size: int
    content_type: str
    created_at: datetime


class DownloadUrlResponse(BaseModel):
    download_url: str
    file_name: str
    expires_in: int | None = None
