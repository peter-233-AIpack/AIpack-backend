from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.deps import get_app_settings, get_db, get_storage
from app.core.config import (
    DatabaseConfig,
    ObjectStorageConfig,
    SecretsConfig,
    Settings,
    StorageBucketsConfig,
    UploadPolicyConfig,
)
from app.db.base import Base
from app.db.models import File, Upload, User  # noqa: F401 - register models
from app.main import create_app
from app.storage.providers.local_mock import LocalMockStorage


@pytest.fixture()
def test_settings() -> Settings:
    return Settings(
        aipack_conf_name="test",
        welcome_message="AIpack test server ok",
        invite_code="TEST_INVITE_2026",
        log_root="",
        upload_policy=UploadPolicyConfig(),
        object_storage=ObjectStorageConfig(
            provider="local",
            buckets=StorageBucketsConfig(
                private="test-private",
                public="test-public",
                logs="test-logs",
            ),
            public_base_url="https://cdn.test.local",
        ),
        database=DatabaseConfig(provider="sqlite", sqlite_path=":memory:"),
        secrets=SecretsConfig(
            user_pw_secret_key="test-password-secret",
            jwt_secret_key="test-jwt-secret",
            backend_callback_secret="test-callback-secret",
        ),
    )


@pytest.fixture()
def db_session() -> Generator[Session, None, None]:
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)
    session = session_factory()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(engine)
        engine.dispose()


@pytest.fixture()
def mock_storage(test_settings: Settings) -> LocalMockStorage:
    return LocalMockStorage(
        storage_cfg=test_settings.object_storage,
        callback_secret=test_settings.secrets.backend_callback_secret,
    )


@pytest.fixture()
def client(
    test_settings: Settings,
    db_session: Session,
    mock_storage: LocalMockStorage,
) -> Generator[TestClient, None, None]:
    app = create_app(settings=test_settings)

    def _override_get_db() -> Generator[Session, None, None]:
        yield db_session

    app.dependency_overrides[get_app_settings] = lambda: test_settings
    app.dependency_overrides[get_db] = _override_get_db
    app.dependency_overrides[get_storage] = lambda: mock_storage

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()
