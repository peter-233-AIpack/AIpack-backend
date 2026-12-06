import os
from functools import lru_cache
from pathlib import Path
from typing import Any, Literal

import dotenv
import yaml
from pydantic import BaseModel, Field

from app.core.constants import (
    DEFAULT_DOWNLOAD_TTL_SECONDS,
    DEFAULT_MAX_FILE_SIZE_BYTES,
    DEFAULT_MULTIPART_CHUNK_SIZE_BYTES,
    DEFAULT_PRESIGN_TTL_SECONDS,
    DEFAULT_SINGLE_UPLOAD_MAX_BYTES,
)


class UploadPolicyConfig(BaseModel):
    max_file_size_bytes: int = DEFAULT_MAX_FILE_SIZE_BYTES
    single_upload_max_bytes: int = DEFAULT_SINGLE_UPLOAD_MAX_BYTES
    multipart_chunk_size_bytes: int = DEFAULT_MULTIPART_CHUNK_SIZE_BYTES
    presign_ttl_seconds: int = DEFAULT_PRESIGN_TTL_SECONDS
    download_ttl_seconds: int = DEFAULT_DOWNLOAD_TTL_SECONDS


class StorageBucketsConfig(BaseModel):
    private: str
    public: str
    logs: str = ""


class TencentCosConfig(BaseModel):
    region: str = "ap-beijing"
    secret_id: str = ""
    secret_key: str = ""
    scheme: str = "https"


class S3StorageConfig(BaseModel):
    endpoint_url: str = ""
    region: str = ""
    access_key_id: str = ""
    secret_access_key: str = ""


class ObjectStorageConfig(BaseModel):
    provider: Literal["tencent_cos", "s3", "local"] = "local"
    buckets: StorageBucketsConfig
    public_base_url: str = ""
    tencent_cos: TencentCosConfig | None = None
    s3: S3StorageConfig | None = None


class DatabaseConfig(BaseModel):
    provider: Literal["mysql", "postgresql", "sqlite"] = "mysql"
    host: str = "127.0.0.1"
    port: int = 3306
    user: str = ""
    password: str = ""
    db: str = ""
    sqlite_path: str = "local_dev.db"
    echo: bool = False


class SecretsConfig(BaseModel):
    user_pw_secret_key: str = ""
    jwt_secret_key: str = ""
    backend_callback_secret: str = ""


class Settings(BaseModel):
    aipack_conf_name: str = "local"
    welcome_message: str = "AIpack server running successfully!"
    invite_code: str = ""
    log_root: str = ""
    cert_file_path: str = ""
    key_file_path: str = ""
    cors_origins: list[str] = Field(
        default_factory=lambda: ["http://localhost:3000", "http://127.0.0.1:3000"]
    )
    upload_policy: UploadPolicyConfig = Field(default_factory=UploadPolicyConfig)
    object_storage: ObjectStorageConfig
    database: DatabaseConfig
    secrets: SecretsConfig


def _expand_env_vars(value: Any) -> Any:
    if isinstance(value, str):
        expanded = os.path.expandvars(value)
        # If an env var like ${MYSQL_PORT} is unset, leave empty string rather than literal ${...}
        if expanded.startswith("${") and expanded.endswith("}"):
            return ""
        return expanded
    if isinstance(value, dict):
        return {k: _expand_env_vars(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_expand_env_vars(item) for item in value]
    return value


def load_raw_config(conf_name: str | None = None, config_dir: str | Path = "configs") -> dict[str, Any]:
    dotenv.load_dotenv()
    resolved_name = conf_name or os.getenv("AIPACK_CONF_NAME", "local")
    config_path = Path(config_dir) / f"{resolved_name}.yml"
    if not config_path.exists():
        raise FileNotFoundError(
            f"Config file '{config_path}' not found. Set AIPACK_CONF_NAME or create the config file."
        )
    with config_path.open("r", encoding="utf-8") as fp:
        raw = yaml.safe_load(fp) or {}
    return _expand_env_vars(raw)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    raw = load_raw_config()
    return Settings.model_validate(raw)
