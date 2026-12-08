from datetime import datetime

from pydantic import BaseModel, Field

from app.core.enums import FileVisibility
from app.storage.types import CompletedPart


class SinglePresignRequest(BaseModel):
    filename: str = Field(min_length=1, max_length=255)
    filesize: int = Field(gt=0)
    visibility: FileVisibility = FileVisibility.PRIVATE
    content_type: str = Field(default="", max_length=128)


class SinglePresignResponse(BaseModel):
    upload_id: int
    object_key: str
    upload_url: str
    expires_at: datetime


class MultipartInitRequest(BaseModel):
    filename: str = Field(min_length=1, max_length=255)
    filesize: int = Field(gt=0)
    visibility: FileVisibility = FileVisibility.PRIVATE
    content_type: str = Field(default="", max_length=128)


class PartUploadUrlItem(BaseModel):
    part_number: int
    content_length: int
    upload_url: str


class MultipartInitResponse(BaseModel):
    upload_id: int
    object_key: str
    chunk_size: int
    total_parts: int
    parts: list[PartUploadUrlItem]
    expires_at: datetime


class SignMultipartPartsRequest(BaseModel):
    part_numbers: list[int] = Field(min_length=1)


class SignMultipartPartsResponse(BaseModel):
    upload_id: int
    parts: list[PartUploadUrlItem]


class CompleteMultipartRequest(BaseModel):
    parts: list[CompletedPart] = Field(min_length=1)
