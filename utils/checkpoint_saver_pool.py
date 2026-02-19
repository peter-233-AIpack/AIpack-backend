import sqlite3

import pymysql
from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.mysql.pymysql import PyMySQLSaver
from langgraph.checkpoint.sqlite import SqliteSaver
from loguru import logger

from utils.helpers.settings import internal_settings as settings


class CheckpointSaverPool:
    def __init__(self, conf: dict):
        self.conf = conf

        self.group_saver_map = {
            "default": self.__sqlite3_saver,
            "sqlite3": self.__sqlite3_saver,
            "mysql": self.__mysql_saver,
        }

    def __sqlite3_saver(self) -> SqliteSaver | None:
        SQLITE_SAVER_PATH = settings.sqlite_saver_path
        checkpointer = SqliteSaver(sqlite3.connect(SQLITE_SAVER_PATH, check_same_thread=False))
        return checkpointer

    def __mysql_saver(self) -> PyMySQLSaver | None:
        MYSQL_SAVER_HOST = settings.database.host
        MYSQL_SAVER_PORT = int(settings.database.port)
        MYSQL_SAVER_USER = settings.database.user
        MYSQL_SAVER_PASSWORD = settings.database.password
        MYSQL_SAVER_DATABASE = settings.database.db

        conn = pymysql.connect(
            host=MYSQL_SAVER_HOST,
            port=MYSQL_SAVER_PORT,
            user=MYSQL_SAVER_USER,
            password=MYSQL_SAVER_PASSWORD,
            database=MYSQL_SAVER_DATABASE,
        )
        checkpointer = PyMySQLSaver(conn)
        checkpointer.setup()
        return checkpointer

    def get_saver(self, group_name: str) -> BaseCheckpointSaver | None:
        if group_name in self.group_saver_map:
            return self.group_saver_map[group_name]()
        else:
            logger.warning(f"Checkpoint saver for group {group_name} not found, use default saver[sqlite3].")
            return self.group_saver_map["default"]()
