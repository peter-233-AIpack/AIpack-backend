from abc import ABC, abstractmethod
from collections.abc import Mapping

from app.core.config import ObjectStorageConfig
from app.core.enums import BucketType
from app.core.exceptions import AIPackException, StatusCode
from app.storage.types import CompletedPart, ObjectMeta, StorageEvent


class BaseObjectStorage(ABC):
    """Vendor-agnostic abstract base class for object storage providers."""

    def __init__(self, storage_cfg: ObjectStorageConfig, callback_secret: str = "") -> None:
        self._callback_secret = callback_secret
        self._public_base_url = storage_cfg.public_base_url.rstrip("/")
        self._buckets: dict[BucketType, str] = {
            BucketType.PRIVATE: storage_cfg.buckets.private,
            BucketType.PUBLIC: storage_cfg.buckets.public,
            BucketType.LOGS: storage_cfg.buckets.logs,
        }

    def _resolve_bucket(self, bucket_type: BucketType) -> str:
        bucket = self._buckets.get(bucket_type, "")
        if not bucket:
            raise AIPackException(StatusCode.BUCKET_NOT_FOUND, message=f"Bucket not configured for {bucket_type}")
        return bucket

    @abstractmethod
    def generate_upload_url(
        self,
        bucket_type: BucketType,
        object_key: str,
        content_length: int,
        content_type: str = "",
        expires_in: int = 900,
    ) -> str:
        """Generate a presigned PUT URL locked to an exact Content-Length."""
        ...

    @abstractmethod
    def init_multipart_upload(
        self,
        bucket_type: BucketType,
        object_key: str,
        content_type: str = "",
    ) -> str:
        """Initiate a multipart upload session and return the provider upload ID."""
        ...

    @abstractmethod
    def generate_part_upload_url(
        self,
        bucket_type: BucketType,
        object_key: str,
        provider_upload_id: str,
        part_number: int,
        content_length: int,
        expires_in: int = 900,
    ) -> str:
        """Generate a presigned PUT URL for a single multipart chunk."""
        ...

    @abstractmethod
    def complete_multipart_upload(
        self,
        bucket_type: BucketType,
        object_key: str,
        provider_upload_id: str,
        parts: list[CompletedPart],
    ) -> ObjectMeta:
        """Complete a multipart upload and return final object metadata."""
        ...

    @abstractmethod
    def generate_download_url(
        self,
        bucket_type: BucketType,
        object_key: str,
        filename: str,
        expires_in: int = 300,
    ) -> str:
        """Generate a short-lived presigned GET URL with Content-Disposition filename."""
        ...

    @abstractmethod
    def get_public_url(self, bucket_type: BucketType, object_key: str) -> str:
        """Build a direct public URL for objects in the public bucket."""
        ...

    @abstractmethod
    def delete_object(self, bucket_type: BucketType, object_key: str) -> None:
        """Delete an object (idempotent when object does not exist)."""
        ...

    @abstractmethod
    def parse_webhook_event(
        self,
        headers: Mapping[str, str],
        raw_body: bytes,
    ) -> list[StorageEvent]:
        """Verify webhook signature and parse provider callback payload into unified events."""
        ...
