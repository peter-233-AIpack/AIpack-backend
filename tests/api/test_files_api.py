from fastapi.testclient import TestClient

from app.core.config import Settings
from app.core.constants import MB
from app.core.enums import BucketType, FileVisibility
from app.core.exceptions import StatusCode
from app.storage.providers.local_mock import LocalMockStorage
from app.storage.types import StorageEventType


def _register_and_login(client: TestClient, invite_code: str, username: str, email: str) -> str:
    reg = client.post(
        "/api/auth/register",
        json={
            "username": username,
            "email": email,
            "password": "password123",
            "invite_code": invite_code,
        },
    )
    assert reg.json()["code"] == StatusCode.SUCCESS.value.code
    login = client.post("/api/auth/login", json={"email": email, "password": "password123"})
    return str(login.json()["data"]["access_token"])


def test_full_upload_list_download_delete_lifecycle(
    client: TestClient,
    test_settings: Settings,
    mock_storage: LocalMockStorage,
) -> None:
    token_a = _register_and_login(client, test_settings.invite_code, "UserA", "a@example.com")
    token_b = _register_and_login(client, test_settings.invite_code, "UserB", "b@example.com")
    headers_a = {"Authorization": f"Bearer {token_a}"}
    headers_b = {"Authorization": f"Bearer {token_b}"}

    # 1. Single private presign + webhook callback
    presign_priv = client.post(
        "/api/uploads/presign",
        headers=headers_a,
        json={
            "filename": "report_2026.pdf",
            "filesize": 1 * MB,
            "visibility": FileVisibility.PRIVATE,
            "content_type": "application/pdf",
        },
    ).json()
    assert presign_priv["code"] == StatusCode.SUCCESS.value.code
    priv_key = presign_priv["data"]["object_key"]

    # 2. Single public presign
    presign_pub = client.post(
        "/api/uploads/presign",
        headers=headers_a,
        json={
            "filename": "avatar.png",
            "filesize": 512 * 1024,
            "visibility": FileVisibility.PUBLIC,
            "content_type": "image/png",
        },
    ).json()
    assert presign_pub["code"] == StatusCode.SUCCESS.value.code
    pub_key = presign_pub["data"]["object_key"]

    # Trigger webhook for both single uploads
    event_data = {
        "events": [
            {
                "event_type": StorageEventType.OBJECT_CREATED,
                "bucket_type": BucketType.PRIVATE,
                "object_key": priv_key,
                "size": 1 * MB,
                "content_type": "application/pdf",
            },
            {
                "event_type": StorageEventType.OBJECT_CREATED,
                "bucket_type": BucketType.PUBLIC,
                "object_key": pub_key,
                "size": 512 * 1024,
                "content_type": "image/png",
            },
        ]
    }
    webhook_payload = {
        "signature": mock_storage.sign_webhook_data(event_data),
        "data": event_data,
    }
    cb_resp = client.post("/api/callback/storage-event", json=webhook_payload).json()
    assert cb_resp["code"] == StatusCode.SUCCESS.value.code
    assert cb_resp["data"]["processed"] == 2

    # Replay webhook is idempotent
    cb_replay = client.post("/api/callback/storage-event", json=webhook_payload).json()
    assert cb_replay["data"]["processed"] == 0

    # 3. Multipart private upload (25MB -> 3 parts: 10MB, 10MB, 5MB)
    mpu_init = client.post(
        "/api/uploads/multipart/init",
        headers=headers_a,
        json={
            "filename": "interview_video.mp4",
            "filesize": 25 * MB,
            "visibility": FileVisibility.PRIVATE,
            "content_type": "video/mp4",
        },
    ).json()
    assert mpu_init["code"] == StatusCode.SUCCESS.value.code
    upload_id = mpu_init["data"]["upload_id"]
    assert mpu_init["data"]["total_parts"] == 3

    # Renew part 2 & 3
    renew = client.post(
        f"/api/uploads/multipart/{upload_id}/sign-parts",
        headers=headers_a,
        json={"part_numbers": [2, 3]},
    ).json()
    assert renew["code"] == StatusCode.SUCCESS.value.code
    assert [p["part_number"] for p in renew["data"]["parts"]] == [2, 3]

    # Complete multipart
    mpu_complete = client.post(
        f"/api/uploads/multipart/{upload_id}/complete",
        headers=headers_a,
        json={
            "parts": [
                {"part_number": 1, "etag": "e1"},
                {"part_number": 2, "etag": "e2"},
                {"part_number": 3, "etag": "e3"},
            ]
        },
    ).json()
    assert mpu_complete["code"] == StatusCode.SUCCESS.value.code
    mpu_file_id = mpu_complete["data"]["file_id"]

    # 4. List private files with pagination & keyword
    list_priv = client.get(
        "/api/files",
        headers=headers_a,
        params={"visibility": FileVisibility.PRIVATE, "offset": 0, "limit": 10},
    ).json()
    assert list_priv["data"]["total"] == 2
    assert len(list_priv["data"]["items"]) == 2
    # Most recent first
    assert list_priv["data"]["items"][0]["file_id"] == mpu_file_id

    list_kw = client.get(
        "/api/files",
        headers=headers_a,
        params={"visibility": FileVisibility.PRIVATE, "keyword": "report"},
    ).json()
    assert list_kw["data"]["total"] == 1
    priv_file_id = list_kw["data"]["items"][0]["file_id"]

    # List public files
    list_pub = client.get(
        "/api/files",
        headers=headers_a,
        params={"visibility": FileVisibility.PUBLIC},
    ).json()
    assert list_pub["data"]["total"] == 1
    pub_file_id = list_pub["data"]["items"][0]["file_id"]

    # 5. Download permissions
    dl_priv_a = client.get(f"/api/files/{priv_file_id}/download", headers=headers_a).json()
    assert dl_priv_a["code"] == StatusCode.SUCCESS.value.code
    assert dl_priv_a["data"]["expires_in"] == test_settings.upload_policy.download_ttl_seconds

    dl_priv_b = client.get(f"/api/files/{priv_file_id}/download", headers=headers_b).json()
    assert dl_priv_b["code"] == StatusCode.ACCESS_DENIED.value.code

    dl_pub_b = client.get(f"/api/files/{pub_file_id}/download", headers=headers_b).json()
    assert dl_pub_b["code"] == StatusCode.SUCCESS.value.code
    assert dl_pub_b["data"]["expires_in"] is None
    assert dl_pub_b["data"]["download_url"].startswith("https://cdn.test.local/")

    # 6. Soft delete permissions & verification
    del_by_b = client.delete(f"/api/files/{priv_file_id}", headers=headers_b).json()
    assert del_by_b["code"] == StatusCode.ACCESS_DENIED.value.code

    del_by_a = client.delete(f"/api/files/{priv_file_id}", headers=headers_a).json()
    assert del_by_a["code"] == StatusCode.SUCCESS.value.code

    dl_after_del = client.get(f"/api/files/{priv_file_id}/download", headers=headers_a).json()
    assert dl_after_del["code"] == StatusCode.FILE_NOT_FOUND.value.code

    list_after_del = client.get(
        "/api/files",
        headers=headers_a,
        params={"visibility": FileVisibility.PRIVATE},
    ).json()
    assert list_after_del["data"]["total"] == 1
