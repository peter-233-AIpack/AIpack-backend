from typing import override
import pymysql
from langgraph.checkpoint.mysql.pymysql import PyMySQLSaver
from utils.checkpoint_saver.base_cs_builder import BaseCheckpointSaverBuilder


class MysqlCheckpointSaverBuilder(BaseCheckpointSaverBuilder):
    @override
    def name(self) -> str:
        return "mysql"

    @override
    def create(self, **kwargs) -> PyMySQLSaver:
        host = kwargs["host"]
        port = int(kwargs["port"])
        user = kwargs["user"]
        password = kwargs["password"]
        database = kwargs["db"]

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
