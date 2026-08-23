import shutil
from pathlib import Path
from typing import Callable, override

from utils.cos_storage.base_cos_storage_helper import BaseCosStorageHelper, CosStorageType, BaseCosStorageHelperBuilder, \
    CosCallbackInfos
from utils.misc.const import MINUTE_SEC, HTTP_METHOD_GET
from utils.misc.exceptions import AIPackException, StatusCode


class TestModeCosStorageHelper(BaseCosStorageHelper):
    def __init__(self, *, tmp_root: str, **kwargs):
        super().__init__(**kwargs)

        # 独立的本地落盘目录，避免污染真实 tmp 目录
        self._root = Path(tmp_root) / "test-mode" / "cos"

    def _get_local_path(self,
                        storage_type: CosStorageType,
                        user_id: int,
                        ai_name: str,
                        filename: str,
                        ) -> Path:
        key = self.get_key(storage_type, user_id, ai_name, filename)
        return self._root / storage_type.value / key

    @override
    def parse_callback_msg(self, data: bytes | str | dict) -> CosCallbackInfos:
        # 测试下直接传递目标回调信息，不做解析
        if isinstance(data, dict):
            return CosCallbackInfos.model_validate(data)
        return CosCallbackInfos.model_validate_json(data)

    @override
    def load(self, storage_type: CosStorageType, user_id: int, ai_name: str, filename: str, with_bytes: bool = True,
             encoding: str = 'utf-8') -> bytes | str:
        p = self._get_local_path(storage_type, user_id, ai_name, filename)
        if not p.exists():
            raise AIPackException(StatusCode.FILE_NOT_FOUND, message=f"test-mode COS 文件不存在: {p}")
        data = p.read_bytes()
        if with_bytes:
            return data
        return data.decode(encoding)

    @override
    def download(self, storage_type: CosStorageType, user_id: int, ai_name: str, filename: str,
                 local_path: str) -> None:
        src = self._get_local_path(storage_type, user_id, ai_name, filename)
        if not src.exists():
            raise AIPackException(StatusCode.FILE_NOT_FOUND, message=f"test-mode COS 文件不存在: {src}")
        dst = Path(local_path)
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dst)

    @override
    def store(self, storage_type: CosStorageType, user_id: int, ai_name: str, filename: str, *,
              data: bytes | str = None, data_local_path: str = None,
              callback: Callable[[int, int], None] | None = None) -> None:
        if data is None and data_local_path is None:
            raise AIPackException(StatusCode.PARAMS_INVALID,
                                  message="test-mode COS store: data 与 data_local_path 至少提供一个")

        dst = self._get_local_path(storage_type, user_id, ai_name, filename)
        dst.parent.mkdir(parents=True, exist_ok=True)

        if data is not None:
            data_bytes = data.encode("utf-8") if isinstance(data, str) else data
            dst.write_bytes(data_bytes)
            return

        # data_local_path
        src = Path(data_local_path)
        if not src.exists():
            raise AIPackException(StatusCode.FILE_NOT_FOUND, message=f"test-mode COS 源文件不存在: {src}")
        shutil.copyfile(src, dst)
        if callback is not None:
            total = src.stat().st_size
            callback(total, total)

    @override
    def delete(self, storage_type: CosStorageType, user_id: int, ai_name: str, filename: str) -> None:
        p = self._get_local_path(storage_type, user_id, ai_name, filename)
        if not p.exists():
            return
        if p.is_file():
            p.unlink()
            return
        # 保守处理：如果不是文件，仍尝试删除
        shutil.rmtree(p)

    @override
    def get_url(self, storage_type: CosStorageType, user_id: int, ai_name: str, filename: str,
                hostname: str = None) -> str:
        # test-mode 下使用 file:// 绝对路径（不依赖网络）
        p = self._get_local_path(storage_type, user_id, ai_name, filename)
        return p.resolve().as_uri()

    @override
    def get_presigned_url(self, storage_type: CosStorageType, user_id: int, ai_name: str, filename: str,
                          expires: int = 10 * MINUTE_SEC, method: str = HTTP_METHOD_GET, **kwargs) -> str:
        # 不做签名，仅拼接 query，保证字符串形态与线上一致（可用于日志/链路调试）
        base = self.get_url(storage_type, user_id, ai_name, filename)
        m = method.upper() if isinstance(method, str) else str(method)
        return f"{base}?expires={expires}&method={m}"


class TestModeCosStorageHelperBuilder(BaseCosStorageHelperBuilder):
    def name(self) -> str:
        return "test-mode"

    def create(self, **kwargs) -> BaseCosStorageHelper:
        tmp_root = kwargs["tmp_root"]
        if not hasattr(self, "_cache"):
            self._cache = {}
        cache: dict[str, BaseCosStorageHelper] = self._cache
        if tmp_root not in cache:
            cache[tmp_root] = TestModeCosStorageHelper(tmp_root=tmp_root)
        return cache[tmp_root]
