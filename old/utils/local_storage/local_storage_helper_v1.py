import shutil
from pathlib import Path
from typing import override
from utils.local_storage.base_local_storage_helper import BaseLocalStorageHelper, LocalStorageType, \
    BaseLocalStorageHelperBuilder
from utils.misc.settings import settings

# 枚举量到本地存储根目录
type_to_base: dict[LocalStorageType, str] = {
    LocalStorageType.TMP: settings.tmp_root,
}


class LocalStorageHelperV1(BaseLocalStorageHelper):
    @override
    def store(self, storage_type: LocalStorageType, filepath: str, data: bytes, cover: bool = False,
              parent_require: bool = True) -> None:
        p_storage_dir = Path(type_to_base[storage_type])
        p_final = p_storage_dir / filepath
        p_parent = p_final.parent

        # 如果父目录不存在且要求父目录存在，则抛出异常
        if (not p_parent.exists()) and parent_require:
            raise FileNotFoundError(f"父目录不存在: {p_parent}")

        # 保证父目录存在
        p_parent.mkdir(parents=True, exist_ok=True)

        # 写入数据
        mode = 'w' if cover else 'a'
        mode += 'b' if isinstance(data, bytes) else ''
        with open(p_final, mode) as f:
            f.write(data)

    @override
    def load(self, storage_type: LocalStorageType, filepath: str, with_bytes: bool = True) -> bytes | str:
        p_storage_dir = Path(type_to_base[storage_type])
        p_final = p_storage_dir / filepath

        # 如果文件不存在，则抛出异常
        if not p_final.exists():
            raise FileNotFoundError(f"文件不存在: {p_final}")

        # 读取文件内容
        mode = 'rb' if with_bytes else 'r'
        with open(p_final, mode) as f:
            data = f.read()
        return data

    @override
    def delete(self, storage_type: LocalStorageType, filepath: str, no_child_require: bool = True) -> None:
        p_storage_dir = Path(type_to_base[storage_type])
        p_final = p_storage_dir / filepath

        # 如果文件/目录不存在，则直接返回
        if not p_final.exists():
            return

        # 如果是文件，直接删除
        if p_final.is_file():
            p_final.unlink()

        # 如果是目录，根据no_child_require删除目录
        if p_final.is_dir():
            if no_child_require:
                if any(p_final.iterdir()):
                    raise ValueError(f"{filepath}目录下有文件/目录，无法删除")
                p_final.rmdir()
            else:
                shutil.rmtree(p_final)

        raise ValueError(f"{filepath}不是文件或目录，无法删除")

    @override
    def get_local_path(self, storage_type: LocalStorageType, filepath: str) -> str:
        p_storage_dir = Path(type_to_base[storage_type])
        p_final = p_storage_dir / filepath
        return str(p_final)


helper = LocalStorageHelperV1()


class LocalStorageHelperV1Builder(BaseLocalStorageHelperBuilder):
    @override
    def name(self) -> str:
        return "v1"

    @override
    def create(self) -> LocalStorageHelperV1:
        """
        复用 LocalStorageHelperV1 实例。

        Returns:
            复用的 LocalStorageHelperV1 实例。
        """
        return helper
