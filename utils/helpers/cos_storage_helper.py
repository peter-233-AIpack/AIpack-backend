import os.path
from enum import Enum
from typing import Callable

from qcloud_cos import CosConfig
from qcloud_cos import CosS3Client
from qcloud_cos.streambody import StreamBody

from utils.utils import get_uuid, safe_remove_local, settings


class TencentCloudRegion:
    AP_BEIJING = 'ap-beijing'


class TencentCosHelper:

    def __init__(self, region: str, secret_id: str | None = None, secret_key: str | None = None,
                 token: str | None = None):
        secret_id = settings.tencent_cloud.secret_id if secret_id is None else secret_id
        secret_key = settings.tencent_cloud.secret_key if secret_key is None else secret_key
        token = None if token is None else token
        scheme = 'https'
        self._config = CosConfig(Region=region, SecretId=secret_id, SecretKey=secret_key, Token=token, Scheme=scheme)
        self._client = CosS3Client(self._config)

    def upload_file(self, bucket_name: str, key: str, content: bytes | None, local_path: str | None,
                    callback: Callable[[int, int], None] = None) -> None:
        RETRY_TIMES = 5
        if content is not None:
            tmp_root = settings.tmp_root
            tmp_file_name = f"{get_uuid()}.tmp"
            tmp_file_path = os.path.join(tmp_root, tmp_file_name)
            with open(tmp_file_path, 'wb') as f:
                f.write(content)
            for _ in range(RETRY_TIMES):
                try:
                    self._client.upload_file(
                        Bucket=bucket_name,
                        Key=key,
                        LocalFilePath=tmp_file_path,
                        progress_callback=callback,
                    )
                    break
                except Exception as e:
                    print(f"Upload file to cos failed, retry: {_}, error: {e}")
            safe_remove_local(tmp_root, tmp_file_path)
        elif local_path is not None:
            for _ in range(RETRY_TIMES):
                try:
                    self._client.upload_file(
                        Bucket=bucket_name,
                        Key=key,
                        LocalFilePath=local_path,
                        progress_callback=callback,
                    )
                    break
                except Exception as e:
                    print(f"Upload file to cos failed, retry: {_}, error: {e}")
        else:
            raise ValueError("content or local_path must be provided at least one")

    def read_file(self, bucket_name: str, key: str) -> bytes:
        response = self._client.get_object(
            Bucket=bucket_name,
            Key=key,
        )
        stream_body: StreamBody = response['Body']

        read_len = 0
        chunk_size = 1024 * 1024
        data: bytearray = bytearray()
        while True:
            chunk = stream_body.read(chunk_size)
            if not chunk:
                break
            read_len += len(chunk)
            data.extend(chunk)
        return bytes(data)

    def download_file(self, bucket_name: str, key: str, local_file_path: str) -> None:
        response = self._client.get_object(
            Bucket=bucket_name,
            Key=key,
        )
        stream_body: StreamBody = response['Body']
        stream_body.get_stream_to_file(local_file_path)

    def copy_file(self, dst_bucket_name: str, dst_key: str, src_bucket_name: str, src_key: str) -> None:
        response = self._client.copy_object(
            Bucket=dst_bucket_name,
            Key=dst_key,
            CopySource={
                'Bucket': src_bucket_name,
                'Key': src_key
            }
        )

    def check_exist(self, bucket_name: str, key: str) -> bool:
        return self._client.object_exists(Bucket=bucket_name, Key=key)

    def delete_file(self, bucket_name: str, key: str) -> None:
        self._client.delete_object(Bucket=bucket_name, Key=key)

    def get_url(self, bucket_name: str, key: str) -> str:
        return self._client.get_object_url(Bucket=bucket_name, Key=key)

    def get_presigned_url(self, bucket_name: str, key: str, method: str, expired: int) -> str:
        return self._client.get_presigned_url(
            Bucket=bucket_name,
            Key=key,
            Method=method,
            Expired=expired,
        )


class CosStorageType(Enum):
    LOG = settings.tencent_cloud.cos.log_bucket_name
    RESULT = settings.tencent_cloud.cos.result_bucket_name
    ARCHIVE = settings.tencent_cloud.cos.archive_bucket_name
    DIRECT = settings.tencent_cloud.cos.direct_bucket_name
    PRIVATE = settings.tencent_cloud.cos.private_bucket_name


class CosStorageHelper:
    def __init__(self, region: str, secret_id: str | None = None, secret_key: str | None = None,
                 token: str | None = None):
        self.helper = TencentCosHelper(region, secret_id, secret_key, token)

    def __params_check(self, type: CosStorageType, userid: int | None, ainame: str | None, filename: str | None):
        if type == CosStorageType.LOG:
            assert filename is not None and filename != '', f'filename is required for COS {type.name}'
        elif type == CosStorageType.RESULT:
            assert userid is not None, f'userid is required for COS {type.name}'
            assert ainame is not None and ainame != '', f'ainame is required for COS {type.name}'
            assert filename is not None and filename != '', f'filename is required for COS {type.name}'
        elif type == CosStorageType.ARCHIVE:
            assert userid is not None, f'userid is required for COS {type.name}'
            assert ainame is not None and ainame != '', f'ainame is required for COS {type.name}'
            assert filename is not None and filename != '', f'filename is required for COS {type.name}'
        elif type == CosStorageType.DIRECT:
            assert filename is not None and filename != '', f'filename is required for COS {type.name}'
        elif type == CosStorageType.PRIVATE:
            assert userid is not None, f'userid is required for COS {type.name}'
            assert filename is not None and filename != '', f'filename is required for COS {type.name}'
        else:
            raise ValueError(f'Unknown COS storage type: {type.name}')

    def get_key(self, type: CosStorageType, userid: int | None, ainame: str | None, filename: str | None):
        if type == CosStorageType.LOG:
            return filename
        elif type == CosStorageType.RESULT:
            return f"{userid}/{ainame}/{filename}"
        elif type == CosStorageType.ARCHIVE:
            return f"{userid}/{ainame}/{filename}"
        elif type == CosStorageType.DIRECT:
            return filename
        elif type == CosStorageType.PRIVATE:
            return f"{userid}/{filename}"
        else:
            raise ValueError(f'Unknown COS storage type: {type.name}')

    def load(self, type: CosStorageType, userid: int | None, ainame: str | None, filename: str | None) -> bytes:
        self.__params_check(type, userid, ainame, filename)
        key = self.get_key(type, userid, ainame, filename)
        bucket_name = type.value
        return self.helper.read_file(bucket_name, key)

    def download(self, type: CosStorageType, userid: int | None, ainame: str | None, filename: str | None,
                 local_file_path: str):
        self.__params_check(type, userid, ainame, filename)
        key = self.get_key(type, userid, ainame, filename)
        bucket_name = type.value
        self.helper.download_file(bucket_name, key, local_file_path)

    def store(self,
              type: CosStorageType,
              userid: int | None=None, ainame: str | None=None, filename: str | None=None,
              key: str | None = None,
              data: bytes | None = None,
              data_local_path: str | None = None,
              callback: Callable[[int, int], None] = None):
        if key is None:
            self.__params_check(type, userid, ainame, filename)
            key = self.get_key(type, userid, ainame, filename)
        else:
            key = key
        bucket_name = type.value

        self.helper.upload_file(bucket_name, key, data, data_local_path, callback)

    def delete(self, type: CosStorageType, userid: int | None, ainame: str | None, filename: str | None):
        self.__params_check(type, userid, ainame, filename)
        key = self.get_key(type, userid, ainame, filename)
        bucket_name = type.value
        self.helper.delete_file(bucket_name, key)

    def get_direct_url(self, filename: str):
        key = filename
        return self.helper.get_url(CosStorageType.DIRECT.value, key)

    def get_presigned_url(self,
                          type: CosStorageType,
                          userid: int | None = None, ainame: str | None = None, filename: str | None = None,
                          method: str = 'GET',
                          expired: int = 5 * 60,
                          key: str | None = None
                          ) -> str:
        """
        Get presigned URL for COS storage.

        :param type: COS storage type
        :param userid: User ID
        :param ainame: AI name
        :param filename: File name
        :param method: HTTP method (e.g., 'GET', 'PUT')
        :param expired: Expiration time in seconds
        :return: Presigned URL
        """
        if key is None:
            self.__params_check(type, userid, ainame, filename)
            key = self.get_key(type, userid, ainame, filename)
        else:
            key = key
        bucket_name = type.value
        return self.helper.get_presigned_url(bucket_name, key, method, expired)
