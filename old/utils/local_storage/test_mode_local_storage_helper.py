import shutil
from pathlib import Path
from typing import override

from utils.local_storage.base_local_storage_helper import (
    BaseLocalStorageHelper,
    BaseLocalStorageHelperBuilder,
    LocalStorageType,
)
from utils.misc.settings import settings


class TestModeLocalStorageHelper(BaseLocalStorageHelper):
    def __init__(self):
        self._root = Path(settings.tmp_root) / "test-mode" / "local"

    def _final_path(self, storage_type: LocalStorageType, filepath: str) -> Path:
        if storage_type != LocalStorageType.TMP:
            raise ValueError(f"Unknown local storage type: {storage_type}")
        return self._root / filepath

    @override
    def store(self,
              storage_type: LocalStorageType,
              filepath: str,
              data: bytes | str,
              cover: bool = False,
              parent_require: bool = True,
              ) -> None:
        p_final = self._final_path(storage_type, filepath)
        p_parent = p_final.parent

        if (not p_parent.exists()) and parent_require:
            raise FileNotFoundError(f"父目录不存在: {p_parent}")

        p_parent.mkdir(parents=True, exist_ok=True)

        mode = 'w' if cover else 'a'
        mode += 'b' if isinstance(data, bytes) else ''
        with open(p_final, mode) as f:
            f.write(data)

    @override
    def load(self,
             storage_type: LocalStorageType,
             filepath: str,
             with_bytes: bool = True,
             ) -> bytes | str:
        p_final = self._final_path(storage_type, filepath)
        if not p_final.exists():
            raise FileNotFoundError(f"文件不存在: {p_final}")
        mode = 'rb' if with_bytes else 'r'
        with open(p_final, mode) as f:
            return f.read()

    @override
    def delete(self,
               storage_type: LocalStorageType,
               filepath: str,
               no_child_require: bool = True,
               ) -> None:
        p_final = self._final_path(storage_type, filepath)
        if not p_final.exists():
            return

        if p_final.is_file():
            p_final.unlink()
            return

        if p_final.is_dir():
            if no_child_require:
                if any(p_final.iterdir()):
                    raise ValueError(f"{filepath}目录下有文件/目录，无法删除")
                p_final.rmdir()
            else:
                shutil.rmtree(p_final)
            return

        raise ValueError(f"{filepath}不是文件或目录，无法删除")

    @override
    def get_local_path(self,
                       storage_type: LocalStorageType,
                       filepath: str,
                       ) -> str:
        return str(self._final_path(storage_type, filepath))


helper = TestModeLocalStorageHelper()


class TestModeLocalStorageHelperBuilder(BaseLocalStorageHelperBuilder):
    @override
    def name(self) -> str:
        return "test-mode"

    @override
    def create(self) -> BaseLocalStorageHelper:
        return helper

