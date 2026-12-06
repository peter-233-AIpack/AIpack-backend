from enum import StrEnum

from pydantic import BaseModel, Field

from app.core.enums import BucketType


class StorageEventType(StrEnum):
    OBJECT_CREATED = "object_created"
    UNKNOWN = "unknown"


class CompletedPart(BaseModel):
    part_number: int = Field(ge=1)
    etag: str = Field(min_length=1)


class ObjectMeta(BaseModel):
    object_key: str
    size: int = 0
    etag: str = ""
    content_type: str = ""


class StorageEvent(BaseModel):
    event_type: StorageEventType
    bucket_type: BucketType
    object_key: str
    size: int = 0
    etag: str = ""
    content_type: str = ""
    event_time: int = 0
    request_id: str = ""
