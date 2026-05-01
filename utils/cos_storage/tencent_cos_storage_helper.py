from utils.cos_storage.base_cos_storage_helper import BaseCosStorageHelper, CosStorageType, BaseCosStorageHelperBuilder
from utils.cos_storage.tencent_dynamic_cos_storage_helper import TencentDynamicCosStorageHelper
from utils.misc.settings import settings

type_name_dict: dict[CosStorageType, str] = {
    CosStorageType.RESULT: settings.tencent_cloud.cos.result_bucket_name,
    CosStorageType.ARCHIVE: settings.tencent_cloud.cos.archive_bucket_name,
    CosStorageType.DIRECT: settings.tencent_cloud.cos.direct_bucket_name,
    CosStorageType.PRIVATE: settings.tencent_cloud.cos.private_bucket_name,
}

secret_id: str = settings.tencent_cloud.secret_id
secret_key: str = settings.tencent_cloud.secret_key
token: None = None
region: str = "ap-beijing"
scheme = 'https'

helper = TencentDynamicCosStorageHelper(
    Region=region, SecretId=secret_id,
    SecretKey=secret_key, Token=token, Scheme=scheme
)


class TencentCosStorageHelperBuilder(BaseCosStorageHelperBuilder):
    def name(self) -> str:
        return 'tencent'

    def create(self, **kwargs) -> BaseCosStorageHelper:
        """
        kwargs: 参见 qcloud_cos.cos_client.CosConfig 中的参数
        """
        return helper
