from uuid import uuid4

import httpx
import pytest

from app.core.config import get_settings
from app.core.constants import KB, MB
from app.core.enums import BucketType
from app.storage.providers.tencent_cos import TencentCosStorage
from app.storage.types import CompletedPart

pytestmark = pytest.mark.cloud


@pytest.fixture()
def dev_cos_storage() -> TencentCosStorage:
    """
    Build a real TencentCosStorage pointing strictly to the dev environment.
    Hard-asserts env & bucket naming to prevent ever touching production.
    """
    get_settings.cache_clear()
    settings = get_settings()

    assert settings.aipack_conf_name == "dev", (
        f"Cloud smoke tests must run with AIPACK_CONF_NAME=dev, got '{settings.aipack_conf_name}'"
    )
    assert settings.object_storage.provider == "tencent_cos", (
        f"Expected provider='tencent_cos', got '{settings.object_storage.provider}'"
    )
    assert "dev" in settings.object_storage.buckets.private, (
        f"Refusing to run smoke test against non-dev bucket: {settings.object_storage.buckets.private}"
    )

    return TencentCosStorage(
        storage_cfg=settings.object_storage,
        callback_secret=settings.secrets.backend_callback_secret,
    )


def test_single_presigned_put_get_and_content_length_enforcement(
    dev_cos_storage: TencentCosStorage,
) -> None:
    object_key = f"test-smoke/single-{uuid4().hex}.txt"
    payload = b"aipack-cos-smoke-test-" * 40  # ~880 bytes
    content_type = "text/plain"

    try:
        upload_url = dev_cos_storage.generate_upload_url(
            bucket_type=BucketType.PRIVATE,
            object_key=object_key,
            content_length=len(payload),
            content_type=content_type,
            expires_in=300,
        )

        # 1. Tampered size must be rejected by COS (403 SignatureDoesNotMatch)
        tampered = payload + b"-extra-bytes"
        bad_resp = httpx.put(
            upload_url,
            content=tampered,
            headers={"Content-Length": str(len(tampered)), "Content-Type": content_type},
            timeout=30.0,
        )
        assert bad_resp.status_code == 403

        # 2. Exact Content-Length upload succeeds
        put_resp = httpx.put(
            upload_url,
            content=payload,
            headers={"Content-Length": str(len(payload)), "Content-Type": content_type},
            timeout=30.0,
        )
        assert put_resp.status_code == 200

        # 3. Presigned GET download returns exact bytes and restores original filename
        download_url = dev_cos_storage.generate_download_url(
            bucket_type=BucketType.PRIVATE,
            object_key=object_key,
            filename="smoke_测试文件.txt",
            expires_in=300,
        )
        get_resp = httpx.get(download_url, timeout=30.0)
        assert get_resp.status_code == 200
        assert get_resp.content == payload
        assert "attachment;" in get_resp.headers.get("content-disposition", "")
    finally:
        dev_cos_storage.delete_object(BucketType.PRIVATE, object_key)


def test_multipart_upload_complete_and_download(
    dev_cos_storage: TencentCosStorage,
) -> None:
    object_key = f"test-smoke/multipart-{uuid4().hex}.bin"
    # Tencent COS requires every non-last part to be >= 1 MB
    part1_bytes = b"A" * (1 * MB)
    part2_bytes = b"B" * (1 * KB)
    expected_total_size = len(part1_bytes) + len(part2_bytes)

    try:
        provider_upload_id = dev_cos_storage.init_multipart_upload(
            bucket_type=BucketType.PRIVATE,
            object_key=object_key,
            content_type="application/octet-stream",
        )

        url_part1 = dev_cos_storage.generate_part_upload_url(
            bucket_type=BucketType.PRIVATE,
            object_key=object_key,
            provider_upload_id=provider_upload_id,
            part_number=1,
            content_length=len(part1_bytes),
            expires_in=300,
        )
        url_part2 = dev_cos_storage.generate_part_upload_url(
            bucket_type=BucketType.PRIVATE,
            object_key=object_key,
            provider_upload_id=provider_upload_id,
            part_number=2,
            content_length=len(part2_bytes),
            expires_in=300,
        )

        resp1 = httpx.put(
            url_part1,
            content=part1_bytes,
            headers={"Content-Length": str(len(part1_bytes))},
            timeout=60.0,
        )
        assert resp1.status_code == 200
        etag1 = resp1.headers["etag"]

        resp2 = httpx.put(
            url_part2,
            content=part2_bytes,
            headers={"Content-Length": str(len(part2_bytes))},
            timeout=60.0,
        )
        assert resp2.status_code == 200
        etag2 = resp2.headers["etag"]

        meta = dev_cos_storage.complete_multipart_upload(
            bucket_type=BucketType.PRIVATE,
            object_key=object_key,
            provider_upload_id=provider_upload_id,
            parts=[
                CompletedPart(part_number=1, etag=etag1),
                CompletedPart(part_number=2, etag=etag2),
            ],
        )
        assert meta.size == expected_total_size

        download_url = dev_cos_storage.generate_download_url(
            bucket_type=BucketType.PRIVATE,
            object_key=object_key,
            filename="multipart_smoke.bin",
            expires_in=300,
        )
        get_resp = httpx.get(download_url, timeout=60.0)
        assert get_resp.status_code == 200
        assert len(get_resp.content) == expected_total_size
        assert get_resp.content[:16] == b"A" * 16
        assert get_resp.content[-16:] == b"B" * 16
    finally:
        dev_cos_storage.delete_object(BucketType.PRIVATE, object_key)
