import io
import json
from typing import Callable, override, Any, cast
from urllib.parse import urlunparse, urlparse
from pydantic import BaseModel, Field
from utils.cos_storage.base_cos_storage_helper import CosCallbackInfos, CosCallbackRecord, CosCallbackEventType
from utils.misc.exceptions import AIPackException, StatusCode
from qcloud_cos import CosConfig, CosS3Client
from qcloud_cos.streambody import StreamBody
from utils.cos_storage.base_cos_storage_helper import BaseCosStorageHelper, CosStorageType, BaseCosStorageHelperBuilder
from utils.misc.const import MINUTE_SEC, HTTP_METHOD_GET, MB


class TencentCosCallbackCosObject(BaseModel):
    url: str
    meta: dict[str, str]
    vid: str
    key: str
    size: int


class TencentCosCallbackCosBucket(BaseModel):
    region: str
    name: str
    appid: str


class TencentCosCallbackCosInfo(BaseModel):
    cos_schema_version: str = Field(alias="cosSchemaVersion")
    cos_object: TencentCosCallbackCosObject = Field(alias="cosObject")
    cos_bucket: TencentCosCallbackCosBucket = Field(alias="cosBucket")
    cos_notification_id: str = Field(alias="cosNotificationId")


class TencentCosCallbackEventInfo(BaseModel):
    event_name: str = Field(alias="eventName")
    event_version: str = Field(alias="eventVersion")
    event_time: int = Field(alias="eventTime")
    event_source: str = Field(alias="eventSource")
    request_parameters: dict[str, Any] = Field(alias="requestParameters")
    event_queue: str = Field(alias="eventQueue")
    reserved_info: str = Field(alias="reservedInfo")
    reqid: int = Field(alias="reqid")


class TencentCallbackCosRecord(BaseModel):
    cos: TencentCosCallbackCosInfo
    event: TencentCosCallbackEventInfo


class TencentCallbackCosInfos(BaseModel):
    """
    腾讯云对象存储回调记录。
    """
    records: list[TencentCallbackCosRecord] = Field(alias="Records")


# https://cloud.tencent.com/document/product/436/12269
class TencentDynamicCosStorageHelper(BaseCosStorageHelper):
    def __init__(self, *, buckets: dict[str, str], **kwargs):
        self._bucket_by_type: dict[CosStorageType, str] = {
            CosStorageType.RESULT: buckets["result"],
            CosStorageType.ARCHIVE: buckets["archive"],
            CosStorageType.DIRECT: buckets["direct"],
            CosStorageType.PRIVATE: buckets["private"],
        }

        self._config = CosConfig(**kwargs)
        self._client = CosS3Client(self._config)

    @override
    def parse_callback_msg(self, data: bytes | str | dict) -> CosCallbackInfos:
        if isinstance(data, bytes) or isinstance(data, str):
            tencent_callback_cos_infos = TencentCallbackCosInfos.model_validate_json(data)
        else:
            tencent_callback_cos_infos = TencentCallbackCosInfos.model_validate(data)

        cos_callback_infos = CosCallbackInfos(records=list())
        for tencent_info in tencent_callback_cos_infos.records:
            # 解析cos_event_type
            if tencent_info.event.event_name.startswith('cos:ObjectCreated:'):
                event_type = CosCallbackEventType.OBJECT_CREATED
            else:
                event_type = CosCallbackEventType.UNKNOWN

            # 处理对象key
            # 原来的格式：/appid/bucket-name/key/to/file
            # 转换为：key/to/file
            origin_key = tencent_info.cos.cos_object.key
            origin_key_elems = origin_key.split('/')
            origin_key_elems = [elem.strip() for elem in origin_key_elems if elem.strip()]
            cos_obj_key = '/'.join(origin_key_elems[2:])

            # 解析bucket type
            bucket_name = tencent_info.cos.cos_bucket.name
            bucket_type = None
            for storage_type, name in self._bucket_by_type.items():
                if bucket_name == name:
                    bucket_type = storage_type
                    break
            if bucket_type is None:
                raise AIPackException(
                    StatusCode.BUCKET_NOT_FOUND,
                    data=f"get bucket_name={bucket_name}, expect={list(self._bucket_by_type.values())}",
                )

            cos_callback_record = CosCallbackRecord(
                cos_obj_url=tencent_info.cos.cos_object.url,
                cos_obj_meta=tencent_info.cos.cos_object.meta,
                cos_obj_key=cos_obj_key,
                cos_obj_size=tencent_info.cos.cos_object.size,

                cos_bucket_region=tencent_info.cos.cos_bucket.region,
                cos_bucket_type=bucket_type,
                cos_bucket_appid=tencent_info.cos.cos_bucket.appid,

                event_type=event_type,
                event_time=tencent_info.event.event_time,
                req_id=str(tencent_info.event.reqid),
            )
            cos_callback_infos.records.append(cos_callback_record)

        return cos_callback_infos

    @override
    def load(self, storage_type: CosStorageType, user_id: int, ai_name: str, filename: str, with_bytes: bool = True,
             encoding: str = 'utf-8') -> bytes | str:
        # 获取文件key
        key = self.get_key(storage_type, user_id, ai_name, filename)

        # 发送请求
        resp = self._client.get_object(
            Bucket=self._bucket_by_type[storage_type],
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
            Bucket=self._bucket_by_type[storage_type],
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
                Bucket=self._bucket_by_type[storage_type],
                Key=key,
                Body=fp,
            )
        else:
            # 本地文件直接SDK上传
            self._client.upload_file(
                Bucket=self._bucket_by_type[storage_type],
                Key=key,
                LocalFilePath=data_local_path,
                progress_callback=callback,
            )

    @override
    def delete(self, storage_type: CosStorageType, user_id: int, ai_name: str, filename: str) -> None:
        key = self.get_key(storage_type, user_id, ai_name, filename)
        self._client.delete_object(
            Bucket=self._bucket_by_type[storage_type],
            Key=key,
        )

    @override
    def get_url(self, storage_type: CosStorageType, user_id: int, ai_name: str, filename: str,
                hostname: str = None) -> str:
        key = self.get_key(storage_type, user_id, ai_name, filename)
        url = self._client.get_object_url(
            Bucket=self._bucket_by_type[storage_type],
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
            Bucket=self._bucket_by_type[storage_type],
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
        config_key = json.dumps(kwargs, sort_keys=True, ensure_ascii=False)
        if config_key not in kwargs_tencent_helper_dict:
            buckets = kwargs.pop("buckets")
            kwargs_tencent_helper_dict[config_key] = TencentDynamicCosStorageHelper(buckets=buckets, **kwargs)
        return kwargs_tencent_helper_dict[config_key]
