import hashlib
import hmac
import json
import threading
from collections.abc import Mapping
from typing import Any, override
from urllib.parse import quote
from uuid import uuid4

from pydantic import BaseModel, Field, ValidationError

from app.core.config import ObjectStorageConfig
from app.core.enums import BucketType
from app.core.exceptions import AIPackException, StatusCode
from app.storage.interface import BaseObjectStorage
from app.storage.types import CompletedPart, ObjectMeta, StorageEvent, StorageEventType


class _MockWebhookEnvelope(BaseModel):
    signature: str
    data: dict[str, Any]


class _MockWebhookData(BaseModel):
    events: list[StorageEvent] = Field(default_factory=list)


class LocalMockStorage(BaseObjectStorage):
    """In-memory mock implementation of BaseObjectStorage for local development and testing."""

    def __init__(self, storage_cfg: ObjectStorageConfig, callback_secret: str = "") -> None:
        super().__init__(storage_cfg, callback_secret=callback_secret)
        if not self._public_base_url:
            self._public_base_url = "http://localhost:8000/mock-public"
        self._lock = threading.RLock()
        self._multipart_sessions: dict[str, dict[str, Any]] = {}
        self.objects: dict[tuple[BucketType, str], ObjectMeta] = {}

    @override
    def generate_upload_url(
        self,
        bucket_type: BucketType,
        object_key: str,
        content_length: int,
        content_type: str = "",
        expires_in: int = 900,
    ) -> str:
        bucket = self._resolve_bucket(bucket_type)
        return (
            f"https://mock-storage.local/{bucket}/{object_key}"
            f"?method=PUT&content_length={content_length}&content_type={quote(content_type)}&expires={expires_in}"
        )

    @override
    def init_multipart_upload(
        self,
        bucket_type: BucketType,
        object_key: str,
        content_type: str = "",
    ) -> str:
        self._resolve_bucket(bucket_type)
        provider_upload_id = f"mock-mpu-{uuid4().hex}"
        with self._lock:
            self._multipart_sessions[provider_upload_id] = {
                "bucket_type": bucket_type,
                "object_key": object_key,
                "content_type": content_type,
                "part_sizes": {},
            }
        return provider_upload_id

    @override
    def generate_part_upload_url(
        self,
        bucket_type: BucketType,
        object_key: str,
        provider_upload_id: str,
        part_number: int,
        content_length: int,
        expires_in: int = 900,
    ) -> str:
        bucket = self._resolve_bucket(bucket_type)
        with self._lock:
            session = self._multipart_sessions.get(provider_upload_id)
            if session is not None:
                session["part_sizes"][part_number] = content_length
        return (
            f"https://mock-storage.local/{bucket}/{object_key}"
            f"?uploadId={provider_upload_id}&partNumber={part_number}"
            f"&content_length={content_length}&expires={expires_in}"
        )

    @override
    def complete_multipart_upload(
        self,
        bucket_type: BucketType,
        object_key: str,
        provider_upload_id: str,
        parts: list[CompletedPart],
    ) -> ObjectMeta:
        self._resolve_bucket(bucket_type)
        with self._lock:
            session = self._multipart_sessions.pop(provider_upload_id, None)
            if session is None:
                raise AIPackException(StatusCode.STORAGE_SERVICE_FAILED, message="Mock multipart session not found")

            part_sizes: dict[int, int] = session["part_sizes"]
            total_size = sum(part_sizes.get(p.part_number, 0) for p in parts)
            combined_etag = hashlib.md5(
                "".join(p.etag for p in sorted(parts, key=lambda x: x.part_number)).encode("utf-8")
            ).hexdigest()
            meta = ObjectMeta(
                object_key=object_key,
                size=total_size,
                etag=f"{combined_etag}-{len(parts)}",
                content_type=session["content_type"],
            )
            self.objects[(bucket_type, object_key)] = meta
        return meta

    @override
    def generate_download_url(
        self,
        bucket_type: BucketType,
        object_key: str,
        filename: str,
        expires_in: int = 300,
    ) -> str:
        bucket = self._resolve_bucket(bucket_type)
        return (
            f"https://mock-storage.local/{bucket}/{object_key}"
            f"?method=GET&filename={quote(filename)}&expires={expires_in}"
        )

    @override
    def get_public_url(self, bucket_type: BucketType, object_key: str) -> str:
        self._resolve_bucket(bucket_type)
        return f"{self._public_base_url}/{object_key.lstrip('/')}"

    @override
    def delete_object(self, bucket_type: BucketType, object_key: str) -> None:
        self._resolve_bucket(bucket_type)
        with self._lock:
            self.objects.pop((bucket_type, object_key), None)

    def sign_webhook_data(self, data: dict[str, Any]) -> str:
        """Helper for tests to generate a valid HMAC-SHA256 webhook signature."""
        data_bytes = json.dumps(data).encode("utf-8")
        return hmac.new(
            self._callback_secret.encode("utf-8"),
            data_bytes,
            hashlib.sha256,
        ).hexdigest()

    @override
    def parse_webhook_event(
        self,
        headers: Mapping[str, str],
        raw_body: bytes,
    ) -> list[StorageEvent]:
        del headers
        try:
            body_dict = json.loads(raw_body.decode("utf-8"))
            envelope = _MockWebhookEnvelope.model_validate(body_dict)
        except (UnicodeDecodeError, json.JSONDecodeError, ValidationError) as exc:
            raise AIPackException(StatusCode.BAD_REQUEST, message="Invalid mock webhook payload") from exc

        expected_sig = self.sign_webhook_data(envelope.data)
        if not hmac.compare_digest(envelope.signature, expected_sig):
            raise AIPackException(StatusCode.INVALID_SIGNATURE)

        try:
            parsed = _MockWebhookData.model_validate(envelope.data)
        except ValidationError as exc:
            raise AIPackException(StatusCode.BAD_REQUEST, message="Invalid mock webhook events") from exc

        with self._lock:
            for event in parsed.events:
                if event.event_type == StorageEventType.OBJECT_CREATED:
                    self.objects[(event.bucket_type, event.object_key)] = ObjectMeta(
                        object_key=event.object_key,
                        size=event.size,
                        etag=event.etag,
                        content_type=event.content_type,
                    )
        return parsed.events
