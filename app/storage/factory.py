from functools import lru_cache

from app.core.config import Settings, get_settings
from app.storage.interface import BaseObjectStorage
from app.storage.providers.local_mock import LocalMockStorage
from app.storage.providers.tencent_cos import TencentCosStorage


def create_object_storage(settings: Settings) -> BaseObjectStorage:
    provider = settings.object_storage.provider
    callback_secret = settings.secrets.backend_callback_secret

    if provider == "tencent_cos":
        return TencentCosStorage(settings.object_storage, callback_secret=callback_secret)
    if provider == "local":
        return LocalMockStorage(settings.object_storage, callback_secret=callback_secret)
    if provider == "s3":
        raise NotImplementedError("S3 provider is not implemented yet.")
    raise ValueError(f"Unsupported object storage provider: {provider}")


@lru_cache(maxsize=1)
def get_object_storage() -> BaseObjectStorage:
    return create_object_storage(get_settings())
