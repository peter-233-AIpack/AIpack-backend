import io
import json
from typing import Callable, override, Any, cast
from urllib.parse import urlunparse, urlparse

from qcloud_cos import CosConfig, CosS3Client
from qcloud_cos.streambody import StreamBody
from utils.cos_storage.base_cos_storage_helper import BaseCosStorageHelper, CosStorageType, BaseCosStorageHelperBuilder
from utils.misc.const import MINUTE_SEC, HTTP_METHOD_GET, MB
from utils.misc.settings import settings

type_name_dict: dict[CosStorageType, str] = {
    CosStorageType.RESULT: settings.tencent_cloud.cos.result_bucket_name,
    CosStorageType.ARCHIVE: settings.tencent_cloud.cos.archive_bucket_name,
    CosStorageType.DIRECT: settings.tencent_cloud.cos.direct_bucket_name,
    CosStorageType.PRIVATE: settings.tencent_cloud.cos.private_bucket_name,
}


# https://cloud.tencent.com/document/product/436/12269
class TencentDynamicCosStorageHelper(BaseCosStorageHelper):
    def __init__(self, **kwargs):
        self._config = CosConfig(**kwargs)
        self._client = CosS3Client(self._config)

    @override
    def load(self, storage_type: CosStorageType, user_id: int, ai_name: str, filename: str, with_bytes: bool = True,
             encoding: str = 'utf-8') -> bytes | str:
        # 获取文件key
        key = self.get_key(storage_type, user_id, ai_name, filename)

        # 发送请求
        resp = self._client.get_object(
            Bucket=type_name_dict[storage_type],
            Key=key,
        )
        stream_body: StreamBody = resp['Body']

        # 读取字节数据
        read_len = 0
        chunk_size = 1 * MB
        data: bytearray = bytearray()
        while True:
            chunk = stream_body.read(chunk_size)
            if not chunk:
                break
            read_len += len(chunk)
            data.extend(chunk)

        # 如果要字节数据，直接返回
        if with_bytes:
            return bytes(data)

        # 否则转换为为字符串
        return data.decode(encoding)

    @override
    def download(self, storage_type: CosStorageType, user_id: int, ai_name: str, filename: str,
                 local_path: str) -> None:
        key = self.get_key(storage_type, user_id, ai_name, filename)
        self._client.download_file(
            Bucket=type_name_dict[storage_type],
            Key=key,
            DestFilePath=local_path,
        )

    @override
    def store(self, storage_type: CosStorageType, user_id: int, ai_name: str, filename: str, *,
              data: bytes | str = None, data_local_path: str = None,
              callback: Callable[[int, int], None] | None = None) -> None:
        # 获取文件key
        key = self.get_key(storage_type, user_id, ai_name, filename)

        # 判断一下来源是data还是data_local_path
        if data is not None:
            # 转换data为字节
            data_bytes = None
            if isinstance(data, str):
                data_bytes = data.encode()
            else:
                data_bytes = data

            # 调用SDK
            fp = io.BytesIO(data_bytes)
            self._client.upload_file_from_buffer(
                Bucket=type_name_dict[storage_type],
                Key=key,
                Body=fp,
            )
        else:
            # 本地文件直接SDK上传
            self._client.upload_file(
                Bucket=type_name_dict[storage_type],
                Key=key,
                LocalFilePath=data_local_path,
                progress_callback=callback,
            )

    @override
    def delete(self, storage_type: CosStorageType, user_id: int, ai_name: str, filename: str) -> None:
        key = self.get_key(storage_type, user_id, ai_name, filename)
        self._client.delete_object(
            Bucket=type_name_dict[storage_type],
            Key=key,
        )

    @override
    def get_url(self, storage_type: CosStorageType, user_id: int, ai_name: str, filename: str,
                hostname: str = None) -> str:
        key = self.get_key(storage_type, user_id, ai_name, filename)
        url = self._client.get_object_url(
            Bucket=type_name_dict[storage_type],
            Key=key,
        )

        if hostname is not None:
            # 替换 hostname
            parsed = urlparse(url)
            new_netloc = hostname
            if parsed.port:
                new_netloc = f"{hostname}:{parsed.port}"
            new_parsed = parsed._replace(netloc=new_netloc)
            new_url = cast(str, urlunparse(new_parsed))
        else:
            new_url = url

        return new_url

    @override
    def get_presigned_url(self, storage_type: CosStorageType, user_id: int, ai_name: str, filename: str,
                          expires: int = 10 * MINUTE_SEC, method: str = HTTP_METHOD_GET, **kwargs) -> str:
        key = self.get_key(storage_type, user_id, ai_name, filename)
        presigned_url = self._client.get_presigned_url(
            Bucket=type_name_dict[storage_type],
            Key=key,
            Expired=expires,
            Method=method,
            **kwargs,
        )
        return presigned_url


kwargs_tencent_helper_dict: dict[str, TencentDynamicCosStorageHelper] = dict()


class TencentDynamicCosStorageHelperBuilder(BaseCosStorageHelperBuilder):
    def name(self) -> str:
        return 'tencent-dynamic'

    def create(self, **kwargs) -> TencentDynamicCosStorageHelper:
        """
        kwargs: 参见 qcloud_cos.cos_client.CosConfig 中的参数
        """
        config_key = json.dumps(kwargs)
        if config_key not in kwargs_tencent_helper_dict:
            kwargs_tencent_helper_dict[config_key] = TencentDynamicCosStorageHelper(**kwargs)
        return kwargs_tencent_helper_dict[config_key]
