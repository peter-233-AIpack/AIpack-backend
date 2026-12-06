import hashlib
import hmac
import json
from collections.abc import Mapping
from typing import Any, override
from urllib.parse import quote

from pydantic import BaseModel, Field, ValidationError
from qcloud_cos import CosConfig, CosS3Client
from qcloud_cos.cos_exception import CosClientError, CosServiceError

from app.core.config import ObjectStorageConfig
from app.core.enums import BucketType
from app.core.exceptions import AIPackException, StatusCode
from app.storage.interface import BaseObjectStorage
from app.storage.types import CompletedPart, ObjectMeta, StorageEvent, StorageEventType


class _CosCallbackObject(BaseModel):
    url: str = ""
    meta: dict[str, str] = Field(default_factory=dict)
    vid: str = ""
    key: str
    size: int = 0


class _CosCallbackBucket(BaseModel):
    region: str = ""
    name: str
    appid: str = ""


class _CosCallbackCosInfo(BaseModel):
    cos_schema_version: str = Field(default="", alias="cosSchemaVersion")
    cos_object: _CosCallbackObject = Field(alias="cosObject")
    cos_bucket: _CosCallbackBucket = Field(alias="cosBucket")
    cos_notification_id: str = Field(default="", alias="cosNotificationId")


class _CosCallbackEventInfo(BaseModel):
    event_name: str = Field(alias="eventName")
    event_time: int = Field(default=0, alias="eventTime")
    reqid: int | str = Field(default="", alias="reqid")


class _CosCallbackRecord(BaseModel):
    cos: _CosCallbackCosInfo
    event: _CosCallbackEventInfo


class _CosCallbackPayload(BaseModel):
    records: list[_CosCallbackRecord] = Field(alias="Records")


class _CosCallbackEnvelope(BaseModel):
    signature: str
    data: dict[str, Any]


class TencentCosStorage(BaseObjectStorage):
    """Tencent Cloud COS implementation of BaseObjectStorage."""

    def __init__(self, storage_cfg: ObjectStorageConfig, callback_secret: str) -> None:
        if storage_cfg.tencent_cos is None:
            raise ValueError("Missing 'object_storage.tencent_cos' configuration for tencent_cos provider.")

        super().__init__(storage_cfg, callback_secret=callback_secret)
        self._bucket_name_to_type: dict[str, BucketType] = {
            name: btype for btype, name in self._buckets.items() if name
        }

        cos_cfg = storage_cfg.tencent_cos
        sdk_config = CosConfig(
            Region=cos_cfg.region,
            SecretId=cos_cfg.secret_id,
            SecretKey=cos_cfg.secret_key,
            Scheme=cos_cfg.scheme,
        )
        self._client = CosS3Client(sdk_config)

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
        headers: dict[str, str] = {"Content-Length": str(content_length)}
        if content_type:
            headers["Content-Type"] = content_type
        try:
            return self._client.get_presigned_url(
                Method="PUT",
                Bucket=bucket,
                Key=object_key,
                Expired=expires_in,
                Headers=headers,
            )
        except (CosClientError, CosServiceError) as exc:
            raise AIPackException(StatusCode.STORAGE_SERVICE_FAILED, message=str(exc)) from exc

    @override
    def init_multipart_upload(
        self,
        bucket_type: BucketType,
        object_key: str,
        content_type: str = "",
    ) -> str:
        bucket = self._resolve_bucket(bucket_type)
        try:
            resp = self._client.create_multipart_upload(
                Bucket=bucket,
                Key=object_key,
                ContentType=content_type or "application/octet-stream",
            )
            return str(resp["UploadId"])
        except (CosClientError, CosServiceError, KeyError) as exc:
            raise AIPackException(StatusCode.STORAGE_SERVICE_FAILED, message=str(exc)) from exc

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
        try:
            return self._client.get_presigned_url(
                Method="PUT",
                Bucket=bucket,
                Key=object_key,
                Expired=expires_in,
                Params={
                    "uploadId": provider_upload_id,
                    "partNumber": str(part_number),
                },
                Headers={"Content-Length": str(content_length)},
            )
        except (CosClientError, CosServiceError) as exc:
            raise AIPackException(StatusCode.STORAGE_SERVICE_FAILED, message=str(exc)) from exc

    @override
    def complete_multipart_upload(
        self,
        bucket_type: BucketType,
        object_key: str,
        provider_upload_id: str,
        parts: list[CompletedPart],
    ) -> ObjectMeta:
        bucket = self._resolve_bucket(bucket_type)
        sorted_parts = sorted(parts, key=lambda p: p.part_number)
        multipart_payload = {
            "Part": [{"PartNumber": p.part_number, "ETag": p.etag} for p in sorted_parts]
        }
        try:
            complete_resp = self._client.complete_multipart_upload(
                Bucket=bucket,
                Key=object_key,
                UploadId=provider_upload_id,
                MultipartUpload=multipart_payload,
            )
            head_resp = self._client.head_object(Bucket=bucket, Key=object_key)
        except (CosClientError, CosServiceError) as exc:
            raise AIPackException(StatusCode.STORAGE_SERVICE_FAILED, message=str(exc)) from exc

        return ObjectMeta(
            object_key=object_key,
            size=int(head_resp.get("Content-Length", 0)),
            etag=str(head_resp.get("ETag") or complete_resp.get("ETag") or "").strip('"'),
            content_type=str(head_resp.get("Content-Type", "")),
        )

    @override
    def generate_download_url(
        self,
        bucket_type: BucketType,
        object_key: str,
        filename: str,
        expires_in: int = 300,
    ) -> str:
        bucket = self._resolve_bucket(bucket_type)
        disposition = f"attachment; filename*=UTF-8''{quote(filename)}"
        try:
            return self._client.get_presigned_url(
                Method="GET",
                Bucket=bucket,
                Key=object_key,
                Expired=expires_in,
                Params={"response-content-disposition": disposition},
            )
        except (CosClientError, CosServiceError) as exc:
            raise AIPackException(StatusCode.STORAGE_SERVICE_FAILED, message=str(exc)) from exc

    @override
    def get_public_url(self, bucket_type: BucketType, object_key: str) -> str:
        if self._public_base_url:
            return f"{self._public_base_url}/{object_key.lstrip('/')}"
        bucket = self._resolve_bucket(bucket_type)
        return self._client.get_object_url(Bucket=bucket, Key=object_key)

    @override
    def delete_object(self, bucket_type: BucketType, object_key: str) -> None:
        bucket = self._resolve_bucket(bucket_type)
        try:
            self._client.delete_object(Bucket=bucket, Key=object_key)
        except (CosClientError, CosServiceError) as exc:
            raise AIPackException(StatusCode.STORAGE_SERVICE_FAILED, message=str(exc)) from exc

    def _resolve_bucket_type_from_callback(self, bucket_name: str, appid: str) -> BucketType:
        if bucket_name in self._bucket_name_to_type:
            return self._bucket_name_to_type[bucket_name]
        full_name = f"{bucket_name}-{appid}" if appid and not bucket_name.endswith(f"-{appid}") else bucket_name
        if full_name in self._bucket_name_to_type:
            return self._bucket_name_to_type[full_name]
        raise AIPackException(
            StatusCode.BUCKET_NOT_FOUND,
            message=f"Unknown callback bucket: {bucket_name}",
        )

    @staticmethod
    def _extract_object_key(raw_key: str) -> str:
        # Tencent COS callback object key format: /{appid}/{bucket-name}/{key/to/file}
        parts = [elem.strip() for elem in raw_key.split("/") if elem.strip()]
        if len(parts) >= 3:
            return "/".join(parts[2:])
        return raw_key.lstrip("/")

    @override
    def parse_webhook_event(
        self,
        headers: Mapping[str, str],
        raw_body: bytes,
    ) -> list[StorageEvent]:
        del headers  # Signature is carried in the SCF JSON envelope body
        try:
            body_dict = json.loads(raw_body.decode("utf-8"))
            envelope = _CosCallbackEnvelope.model_validate(body_dict)
        except (UnicodeDecodeError, json.JSONDecodeError, ValidationError) as exc:
            raise AIPackException(StatusCode.BAD_REQUEST, message="Invalid webhook payload") from exc

        data_bytes = json.dumps(envelope.data).encode("utf-8")
        expected_sig = hmac.new(
            self._callback_secret.encode("utf-8"),
            data_bytes,
            hashlib.sha256,
        ).hexdigest()
        if not hmac.compare_digest(envelope.signature, expected_sig):
            raise AIPackException(StatusCode.INVALID_SIGNATURE)

        try:
            payload = _CosCallbackPayload.model_validate(envelope.data)
        except ValidationError as exc:
            raise AIPackException(StatusCode.BAD_REQUEST, message="Invalid COS Records payload") from exc

        events: list[StorageEvent] = []
        for record in payload.records:
            event_type = (
                StorageEventType.OBJECT_CREATED
                if record.event.event_name.startswith("cos:ObjectCreated:")
                else StorageEventType.UNKNOWN
            )
            bucket_type = self._resolve_bucket_type_from_callback(
                record.cos.cos_bucket.name,
                record.cos.cos_bucket.appid,
            )
            object_key = self._extract_object_key(record.cos.cos_object.key)
            meta = record.cos.cos_object.meta
            events.append(
                StorageEvent(
                    event_type=event_type,
                    bucket_type=bucket_type,
                    object_key=object_key,
                    size=record.cos.cos_object.size,
                    etag=meta.get("ETag", "").strip('"'),
                    content_type=meta.get("Content-Type", ""),
                    event_time=record.event.event_time,
                    request_id=str(record.event.reqid),
                )
            )
        return events
