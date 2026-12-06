import json

from utils.cos_storage.base_cos_storage_helper import BaseCosStorageHelper, BaseCosStorageHelperBuilder
from utils.cos_storage.tencent_dynamic_cos_storage_helper import TencentDynamicCosStorageHelper


class TencentCosStorageHelperBuilder(BaseCosStorageHelperBuilder):
    def name(self) -> str:
        return 'tencent'

    def create(self, **kwargs) -> BaseCosStorageHelper:
        """
        kwargs: 参见 qcloud_cos.cos_client.CosConfig 中的参数
        """
        secret_id = kwargs.pop("secret_id")
        secret_key = kwargs.pop("secret_key")
        region = kwargs.pop("region", "ap-beijing")
        scheme = kwargs.pop("scheme", "https")
        token = kwargs.pop("token", None)
        buckets = kwargs.pop("buckets")

        cos_kwargs = {
            "Region": region,
            "SecretId": secret_id,
            "SecretKey": secret_key,
            "Token": token,
            "Scheme": scheme,
            **kwargs,
        }

        cache_key = json.dumps({"buckets": buckets, **cos_kwargs}, sort_keys=True, ensure_ascii=False)
        if not hasattr(self, "_cache"):
            self._cache = {}
        cache: dict[str, BaseCosStorageHelper] = self._cache
        if cache_key not in cache:
            cache[cache_key] = TencentDynamicCosStorageHelper(buckets=buckets, **cos_kwargs)
        return cache[cache_key]
