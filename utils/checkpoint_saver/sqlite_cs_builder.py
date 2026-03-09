import sqlite3
from typing import override
from langgraph.checkpoint.sqlite import SqliteSaver
from utils.checkpoint_saver.base_cs_builder import BaseCheckpointSaverBuilder
from utils.misc.settings import settings


class SqliteCheckpointSaverBuilder(BaseCheckpointSaverBuilder):
    @override
    def name(self) -> str:
        return "sqlite"

    @override
    def create(self) -> SqliteSaver:
        sqlite_saver_path = settings.sqlite_saver_path
        checkpointer = SqliteSaver(sqlite3.connect(sqlite_saver_path, check_same_thread=False))
        checkpointer.setup()
        return checkpointer
