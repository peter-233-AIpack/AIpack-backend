import sqlite3
from typing import override
from langgraph.checkpoint.sqlite import SqliteSaver
from utils.checkpoint_saver.base_cs_builder import BaseCheckpointSaverBuilder


class SqliteCheckpointSaverBuilder(BaseCheckpointSaverBuilder):
    @override
    def name(self) -> str:
        return "sqlite"

    @override
    def create(self, **kwargs) -> SqliteSaver:
        sqlite_saver_path = kwargs["path"]
        check_same_thread = bool(kwargs.get("check_same_thread", False))
        checkpointer = SqliteSaver(sqlite3.connect(sqlite_saver_path, check_same_thread=check_same_thread))
        checkpointer.setup()
        return checkpointer
