import json
import logging
import os.path
from enum import Enum
from logging import getLevelName
from typing import Union
from loguru import logger

from utils.utils import settings

log_root = settings.log_root
log_path = os.path.join(log_root, "{time:YYYYMMDD}-runtime.log")
logger.add(
    log_path,
    rotation="00:00",
    level="INFO"
)


class LocalStorageType(Enum):
    TMP = settings.tmp_root


class LocalStorageHelper:
    def log(self, reqeust_id: str, msg: str, level: Union[int, str] = logging.INFO):
        """
        记录日志到LOGURU日志文件中
        :param msg: 日志消息
        :param level: 日志级别，默认INFO
        """
        if isinstance(level, int):
            level = getLevelName(level)

        msg = f"[{reqeust_id:<32}] {msg}"
        logger.log(level, msg)

    def store(self, log_type: LocalStorageType, filename: str, data: any, override: bool = False):
        """
        Store the message to the specified log file.
        存储数据

        :param log_type: 日志类型（存储到哪个文件）
        :param filename: 文件名
        :param data: 数据
        :param override: 是否覆盖已有的数据，默认False
        """
        filepath = os.path.join(log_type.value, filename)

        write_data = None
        if isinstance(data, str):
            write_data = data
        elif isinstance(data, dict):
            write_data = json.dumps(data, ensure_ascii=False, indent=2)
        elif isinstance(data, bytes):
            write_data = data
        else:
            write_data = str(data)

        if isinstance(write_data, bytes):
            with open(filepath, 'wb' if override else 'ab') as f:
                f.write(write_data)
        else:
            with open(filepath, 'w' if override else 'a', encoding='utf-8') as f:
                f.write(write_data)

    def load(self, log_type: LocalStorageType, filename: str) -> bytes:
        """
        Load the message from the specified log file.
        加载数据

        :param filename: 文件名
        :param log_type: 日志类型（存储到哪个文件）
        :return: 数据
        """
        filepath = os.path.join(log_type.value, filename)
        with open(filepath, 'rb') as f:
            return f.read()

    def delete(self, log_type: LocalStorageType, filename: str):
        """
        Delete the specified log file.
        删除文件

        :param filename: 文件名
        :param log_type: 日志类型（存储到哪个文件）
        """
        filepath = os.path.join(log_type.value, filename)
        if os.path.exists(filepath):
            os.remove(filepath)

    def get_local_path(self, log_type: LocalStorageType, filename: str) -> str:
        """
        获取文件的本地路径

        :param filename: 文件名
        :param log_type: 日志类型（存储到哪个文件）
        :return: 文件的本地路径
        """
        return os.path.join(log_type.value, filename)
