from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.enums import UserRole
from app.core.exceptions import StatusCode
from app.core.security import create_access_token, hash_password
from app.repositories.user_repo import UserRepository


def test_health_check(client: TestClient) -> None:
    resp = client.get("/api")
    assert resp.status_code == 200
    assert resp.json() == {"message": "AIpack test server ok"}


def test_register_login_and_me_flow(client: TestClient, test_settings: Settings) -> None:
    # Wrong invite code rejected
    bad_resp = client.post(
        "/api/auth/register",
        json={
            "username": "Alice",
            "email": "Alice@Example.com",
            "password": "password123",
            "invite_code": "WRONG_CODE",
        },
    )
    assert bad_resp.status_code == 200
    assert bad_resp.json()["code"] == StatusCode.ACCESS_DENIED.value.code

    # Valid registration
    reg_resp = client.post(
        "/api/auth/register",
        json={
            "username": "Alice",
            "email": "Alice@Example.com",
            "password": "password123",
            "invite_code": test_settings.invite_code,
        },
    )
    assert reg_resp.status_code == 200
    assert reg_resp.json()["code"] == StatusCode.SUCCESS.value.code

    # Duplicate email (case-insensitive) rejected
    dup_resp = client.post(
        "/api/auth/register",
        json={
            "username": "Alice2",
            "email": "alice@example.com",
            "password": "password123",
            "invite_code": test_settings.invite_code,
        },
    )
    assert dup_resp.json()["code"] == StatusCode.EMAIL_ALREADY_REGISTERED.value.code

    # Wrong password rejected
    bad_pw = client.post(
        "/api/auth/login",
        json={"email": "alice@example.com", "password": "wrong"},
    )
    assert bad_pw.json()["code"] == StatusCode.PASSWORD_INCORRECT.value.code

    # Login succeeds
    login_resp = client.post(
        "/api/auth/login",
        json={"email": "ALICE@example.com", "password": "password123"},
    )
    body = login_resp.json()
    assert body["code"] == StatusCode.SUCCESS.value.code
    token = body["data"]["access_token"]
    assert token

    # /api/auth/me without token fails
    no_auth = client.get("/api/auth/me")
    assert no_auth.json()["code"] == StatusCode.INVALID_TOKEN.value.code

    # /api/auth/me with token succeeds
    me_resp = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    me_body = me_resp.json()
    assert me_body["code"] == StatusCode.SUCCESS.value.code
    assert me_body["data"]["email"] == "alice@example.com"
    assert me_body["data"]["role"] == UserRole.CLIENT


def test_admin_docs_access_control(
    client: TestClient,
    db_session: Session,
    test_settings: Settings,
) -> None:
    repo = UserRepository()
    admin = repo.create(
        db_session,
        username="admin",
        email="admin@example.com",
        password_hash=hash_password("adminpass", test_settings.secrets.user_pw_secret_key),
        role=UserRole.ADMIN,
    )
    normal = repo.create(
        db_session,
        username="client",
        email="client@example.com",
        password_hash=hash_password("clientpass", test_settings.secrets.user_pw_secret_key),
        role=UserRole.CLIENT,
    )
    db_session.commit()

    client_token = create_access_token(normal.user_id, normal.role, test_settings.secrets.jwt_secret_key)
    admin_token = create_access_token(admin.user_id, admin.role, test_settings.secrets.jwt_secret_key)

    denied = client.get("/openapi.json", headers={"Authorization": f"Bearer {client_token}"})
    assert denied.json()["code"] == StatusCode.ACCESS_DENIED.value.code

    allowed = client.get("/openapi.json", headers={"Authorization": f"Bearer {admin_token}"})
    assert allowed.status_code == 200
    assert "paths" in allowed.json()
