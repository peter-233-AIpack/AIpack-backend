from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.enums import (
    FileVisibility,
    UploadMode,
    UploadStatus,
    bucket_type_to_visibility,
    visibility_to_bucket_type,
)
from app.core.exceptions import AIPackException, StatusCode
from app.core.logging import get_logger
from app.db.models.file import File
from app.repositories.file_repo import FileRepository
from app.repositories.upload_repo import UploadRepository
from app.storage.interface import BaseObjectStorage
from app.storage.key_builder import build_object_key, validate_filename
from app.storage.types import CompletedPart, StorageEventType

logger = get_logger(__name__)


@dataclass(frozen=True, slots=True)
class SinglePresignResult:
    upload_id: int
    object_key: str
    upload_url: str
    expires_at: datetime


@dataclass(frozen=True, slots=True)
class PartUploadUrl:
    part_number: int
    content_length: int
    upload_url: str


@dataclass(frozen=True, slots=True)
class MultipartInitResult:
    upload_id: int
    object_key: str
    chunk_size: int
    total_parts: int
    parts: list[PartUploadUrl]
    expires_at: datetime


def compute_part_sizes(total_size: int, chunk_size: int) -> list[tuple[int, int]]:
    """Split total_size into exact (part_number, part_size) pairs starting at 1."""
    if total_size <= 0 or chunk_size <= 0:
        raise AIPackException(StatusCode.BAD_REQUEST, message="File size and chunk size must be positive")

    full_parts, remainder = divmod(total_size, chunk_size)
    result: list[tuple[int, int]] = [(idx, chunk_size) for idx in range(1, full_parts + 1)]
    if remainder > 0:
        result.append((full_parts + 1, remainder))
    return result


class UploadService:
    """Presigned single-PUT upload, backend-controlled multipart upload, and webhook ingestion."""

    def __init__(
        self,
        settings: Settings,
        storage: BaseObjectStorage,
        upload_repo: UploadRepository | None = None,
        file_repo: FileRepository | None = None,
    ) -> None:
        self._settings = settings
        self._storage = storage
        self._upload_repo = upload_repo or UploadRepository()
        self._file_repo = file_repo or FileRepository()

    def create_single_upload(
        self,
        session: Session,
        *,
        user_id: int,
        filename: str,
        filesize: int,
        visibility: FileVisibility,
        content_type: str = "",
    ) -> SinglePresignResult:
        policy = self._settings.upload_policy
        if filesize <= 0:
            raise AIPackException(StatusCode.BAD_REQUEST, message="File size must be positive")
        if filesize > policy.single_upload_max_bytes:
            raise AIPackException(
                StatusCode.FILE_SIZE_EXCEEDED,
                message=f"Single upload exceeds {policy.single_upload_max_bytes} bytes; use multipart upload instead",
            )

        cleaned_name = validate_filename(filename)
        now = datetime.now(UTC)
        object_key = build_object_key(visibility=visibility, user_id=user_id, filename=cleaned_name, now=now)
        bucket_type = visibility_to_bucket_type(visibility)

        upload_url = self._storage.generate_upload_url(
            bucket_type=bucket_type,
            object_key=object_key,
            content_length=filesize,
            content_type=content_type,
            expires_in=policy.presign_ttl_seconds,
        )
        expires_at = now + timedelta(seconds=policy.presign_ttl_seconds)

        upload = self._upload_repo.create(
            session,
            user_id=user_id,
            visibility=visibility,
            object_key=object_key,
            origin_name=cleaned_name,
            expected_size=filesize,
            content_type=content_type,
            upload_mode=UploadMode.SINGLE,
            provider_upload_id="",
            expires_at=expires_at,
        )
        session.commit()
        return SinglePresignResult(
            upload_id=upload.upload_id,
            object_key=object_key,
            upload_url=upload_url,
            expires_at=expires_at,
        )

    def init_multipart_upload(
        self,
        session: Session,
        *,
        user_id: int,
        filename: str,
        filesize: int,
        visibility: FileVisibility,
        content_type: str = "",
    ) -> MultipartInitResult:
        policy = self._settings.upload_policy
        if filesize <= 0:
            raise AIPackException(StatusCode.BAD_REQUEST, message="File size must be positive")
        if filesize > policy.max_file_size_bytes:
            raise AIPackException(
                StatusCode.FILE_SIZE_EXCEEDED,
                message=f"File size exceeds maximum allowed {policy.max_file_size_bytes} bytes",
            )

        cleaned_name = validate_filename(filename)
        now = datetime.now(UTC)
        object_key = build_object_key(visibility=visibility, user_id=user_id, filename=cleaned_name, now=now)
        bucket_type = visibility_to_bucket_type(visibility)

        part_sizes = compute_part_sizes(filesize, policy.multipart_chunk_size_bytes)
        provider_upload_id = self._storage.init_multipart_upload(
            bucket_type=bucket_type,
            object_key=object_key,
            content_type=content_type,
        )

        signed_parts = [
            PartUploadUrl(
                part_number=part_num,
                content_length=part_len,
                upload_url=self._storage.generate_part_upload_url(
                    bucket_type=bucket_type,
                    object_key=object_key,
                    provider_upload_id=provider_upload_id,
                    part_number=part_num,
                    content_length=part_len,
                    expires_in=policy.presign_ttl_seconds,
                ),
            )
            for part_num, part_len in part_sizes
        ]

        expires_at = now + timedelta(seconds=policy.presign_ttl_seconds)
        upload = self._upload_repo.create(
            session,
            user_id=user_id,
            visibility=visibility,
            object_key=object_key,
            origin_name=cleaned_name,
            expected_size=filesize,
            content_type=content_type,
            upload_mode=UploadMode.MULTIPART,
            provider_upload_id=provider_upload_id,
            expires_at=expires_at,
        )
        session.commit()
        return MultipartInitResult(
            upload_id=upload.upload_id,
            object_key=object_key,
            chunk_size=policy.multipart_chunk_size_bytes,
            total_parts=len(signed_parts),
            parts=signed_parts,
            expires_at=expires_at,
        )

    def sign_multipart_parts(
        self,
        session: Session,
        *,
        user_id: int,
        upload_id: int,
        part_numbers: list[int],
    ) -> list[PartUploadUrl]:
        upload = self._upload_repo.get_by_id(session, upload_id)
        if upload is None:
            raise AIPackException(StatusCode.UPLOAD_NOT_FOUND)
        if upload.user_id != user_id:
            raise AIPackException(StatusCode.ACCESS_DENIED)
        if upload.upload_mode != UploadMode.MULTIPART:
            raise AIPackException(StatusCode.BAD_REQUEST, message="Upload session is not a multipart upload")
        if upload.status != UploadStatus.UPLOADING:
            raise AIPackException(StatusCode.UPLOAD_INVALID_STATE)

        policy = self._settings.upload_policy
        part_size_map = dict(compute_part_sizes(upload.expected_size, policy.multipart_chunk_size_bytes))
        if not part_numbers or len(set(part_numbers)) != len(part_numbers):
            raise AIPackException(StatusCode.INVALID_PART_LIST)
        if any(pn not in part_size_map for pn in part_numbers):
            raise AIPackException(StatusCode.INVALID_PART_LIST)

        bucket_type = visibility_to_bucket_type(FileVisibility(upload.visibility))
        return [
            PartUploadUrl(
                part_number=pn,
                content_length=part_size_map[pn],
                upload_url=self._storage.generate_part_upload_url(
                    bucket_type=bucket_type,
                    object_key=upload.object_key,
                    provider_upload_id=upload.provider_upload_id,
                    part_number=pn,
                    content_length=part_size_map[pn],
                    expires_in=policy.presign_ttl_seconds,
                ),
            )
            for pn in sorted(part_numbers)
        ]

    def complete_multipart_upload(
        self,
        session: Session,
        *,
        user_id: int,
        upload_id: int,
        parts: list[CompletedPart],
    ) -> File:
        upload = self._upload_repo.get_by_id(session, upload_id)
        if upload is None:
            raise AIPackException(StatusCode.UPLOAD_NOT_FOUND)
        if upload.user_id != user_id:
            raise AIPackException(StatusCode.ACCESS_DENIED)
        if upload.upload_mode != UploadMode.MULTIPART:
            raise AIPackException(StatusCode.BAD_REQUEST, message="Upload session is not a multipart upload")
        if upload.status != UploadStatus.UPLOADING:
            raise AIPackException(StatusCode.UPLOAD_INVALID_STATE)

        policy = self._settings.upload_policy
        expected_part_numbers = {
            pn for pn, _ in compute_part_sizes(upload.expected_size, policy.multipart_chunk_size_bytes)
        }
        submitted_numbers = [p.part_number for p in parts]
        if len(submitted_numbers) != len(expected_part_numbers) or set(submitted_numbers) != expected_part_numbers:
            raise AIPackException(StatusCode.INVALID_PART_LIST)

        visibility = FileVisibility(upload.visibility)
        bucket_type = visibility_to_bucket_type(visibility)
        meta = self._storage.complete_multipart_upload(
            bucket_type=bucket_type,
            object_key=upload.object_key,
            provider_upload_id=upload.provider_upload_id,
            parts=parts,
        )

        now = datetime.now(UTC)
        marked = self._upload_repo.mark_completed_if_uploading(session, upload.upload_id, completed_at=now)
        if not marked:
            session.rollback()
            raise AIPackException(StatusCode.UPLOAD_INVALID_STATE)

        file_obj = self._file_repo.create(
            session,
            user_id=upload.user_id,
            visibility=visibility,
            file_name=upload.origin_name,
            object_key=upload.object_key,
            file_size=meta.size or upload.expected_size,
            content_type=meta.content_type or upload.content_type,
        )
        session.commit()
        return file_obj

    def handle_storage_webhook(
        self,
        session: Session,
        *,
        headers: Mapping[str, str],
        raw_body: bytes,
    ) -> int:
        events = self._storage.parse_webhook_event(headers=headers, raw_body=raw_body)
        processed = 0

        for event in events:
            if event.event_type != StorageEventType.OBJECT_CREATED:
                logger.info("Ignoring non-ObjectCreated storage event: %s", event.event_type)
                continue

            visibility = bucket_type_to_visibility(event.bucket_type)
            if visibility is None:
                logger.info("Ignoring storage event for non-file bucket: %s", event.bucket_type)
                continue

            now = datetime.now(UTC)
            upload = self._upload_repo.mark_completed_by_key_if_uploading(
                session,
                object_key=event.object_key,
                visibility=visibility,
                completed_at=now,
            )
            if upload is None:
                logger.info(
                    "Skipping duplicate or unknown upload webhook for key=%s visibility=%s",
                    event.object_key,
                    visibility,
                )
                continue

            self._file_repo.create(
                session,
                user_id=upload.user_id,
                visibility=visibility,
                file_name=upload.origin_name,
                object_key=upload.object_key,
                file_size=event.size or upload.expected_size,
                content_type=event.content_type or upload.content_type,
            )
            session.commit()
            processed += 1

        return processed
