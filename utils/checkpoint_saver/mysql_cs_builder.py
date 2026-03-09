from typing import override
import pymysql
from langgraph.checkpoint.mysql.pymysql import PyMySQLSaver
from utils.checkpoint_saver.base_cs_builder import BaseCheckpointSaverBuilder
from utils.misc.settings import settings


class MysqlCheckpointSaverBuilder(BaseCheckpointSaverBuilder):
    @override
    def name(self) -> str:
        return "mysql"

    @override
    def create(self) -> PyMySQLSaver:
        host = settings.database.host
        port = int(settings.database.port)
        user = settings.database.user
        password = settings.database.password
        database = settings.database.db

        conn = pymysql.connect(
            host=host,
            port=port,
            user=user,
            password=password,
            database=database,
        )
        checkpointer = PyMySQLSaver(conn)
        checkpointer.setup()
        return checkpointer
