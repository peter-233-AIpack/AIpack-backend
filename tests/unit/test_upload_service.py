import json

import pytest
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.constants import MB
from app.core.enums import BucketType, FileVisibility
from app.core.exceptions import AIPackException, StatusCode
from app.repositories.file_repo import FileRepository
from app.services.upload_service import UploadService, compute_part_sizes
from app.storage.providers.local_mock import LocalMockStorage
from app.storage.types import CompletedPart, StorageEventType


def test_compute_part_sizes_exact_and_remainder() -> None:
    assert compute_part_sizes(20 * MB, 10 * MB) == [(1, 10 * MB), (2, 10 * MB)]
    assert compute_part_sizes(25 * MB, 10 * MB) == [(1, 10 * MB), (2, 10 * MB), (3, 5 * MB)]
    assert compute_part_sizes(1, 10 * MB) == [(1, 1)]

    with pytest.raises(AIPackException) as exc_info:
        compute_part_sizes(0, 10 * MB)
    assert exc_info.value.status_code == StatusCode.BAD_REQUEST


def test_single_upload_size_limit_and_webhook_idempotency(
    db_session: Session,
    test_settings: Settings,
    mock_storage: LocalMockStorage,
) -> None:
    service = UploadService(settings=test_settings, storage=mock_storage)
    file_repo = FileRepository()

    # Reject > 100MB on single upload
    with pytest.raises(AIPackException) as exc_info:
        service.create_single_upload(
            db_session,
            user_id=10001,
            filename="huge.zip",
            filesize=101 * MB,
            visibility=FileVisibility.PRIVATE,
        )
    assert exc_info.value.status_code == StatusCode.FILE_SIZE_EXCEEDED

    # Valid single upload
    presign = service.create_single_upload(
        db_session,
        user_id=10001,
        filename="doc.pdf",
        filesize=2 * MB,
        visibility=FileVisibility.PRIVATE,
        content_type="application/pdf",
    )

    event_data = {
        "events": [
            {
                "event_type": StorageEventType.OBJECT_CREATED,
                "bucket_type": BucketType.PRIVATE,
                "object_key": presign.object_key,
                "size": 2 * MB,
                "content_type": "application/pdf",
            }
        ]
    }
    raw_body = json.dumps(
        {"signature": mock_storage.sign_webhook_data(event_data), "data": event_data}
    ).encode("utf-8")

    # First webhook creates the file
    assert service.handle_storage_webhook(db_session, headers={}, raw_body=raw_body) == 1
    # Replay webhook is strictly idempotent
    assert service.handle_storage_webhook(db_session, headers={}, raw_body=raw_body) == 0

    items, total = file_repo.list_by_user(
        db_session,
        user_id=10001,
        visibility=FileVisibility.PRIVATE,
    )
    assert total == 1
    assert items[0].object_key == presign.object_key
    assert items[0].file_size == 2 * MB


def test_multipart_upload_flow_and_duplicate_webhook_ignored(
    db_session: Session,
    test_settings: Settings,
    mock_storage: LocalMockStorage,
) -> None:
    service = UploadService(settings=test_settings, storage=mock_storage)

    init_res = service.init_multipart_upload(
        db_session,
        user_id=10001,
        filename="video.mp4",
        filesize=25 * MB,
        visibility=FileVisibility.PRIVATE,
        content_type="video/mp4",
    )
    assert init_res.total_parts == 3
    assert [p.content_length for p in init_res.parts] == [10 * MB, 10 * MB, 5 * MB]

    # Renew part 3 URL
    renewed = service.sign_multipart_parts(
        db_session,
        user_id=10001,
        upload_id=init_res.upload_id,
        part_numbers=[3],
    )
    assert len(renewed) == 1
    assert renewed[0].part_number == 3
    assert renewed[0].content_length == 5 * MB

    # Invalid part number rejected
    with pytest.raises(AIPackException) as exc_info:
        service.sign_multipart_parts(
            db_session,
            user_id=10001,
            upload_id=init_res.upload_id,
            part_numbers=[4],
        )
    assert exc_info.value.status_code == StatusCode.INVALID_PART_LIST

    # Complete multipart upload
    completed_file = service.complete_multipart_upload(
        db_session,
        user_id=10001,
        upload_id=init_res.upload_id,
        parts=[
            CompletedPart(part_number=1, etag="etag-1"),
            CompletedPart(part_number=2, etag="etag-2"),
            CompletedPart(part_number=3, etag="etag-3"),
        ],
    )
    assert completed_file.file_size == 25 * MB
    assert completed_file.object_key == init_res.object_key

    # Subsequent ObjectCreated webhook for the same multipart object is safely ignored
    event_data = {
        "events": [
            {
                "event_type": StorageEventType.OBJECT_CREATED,
                "bucket_type": BucketType.PRIVATE,
                "object_key": init_res.object_key,
                "size": 25 * MB,
                "content_type": "video/mp4",
            }
        ]
    }
    raw_body = json.dumps(
        {"signature": mock_storage.sign_webhook_data(event_data), "data": event_data}
    ).encode("utf-8")
    assert service.handle_storage_webhook(db_session, headers={}, raw_body=raw_body) == 0
