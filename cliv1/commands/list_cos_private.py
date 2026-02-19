from typing import Any

from cliv1.base_command import BaseCommand, output_result, CommandState
from utils.helpers.db_storage_helper import DBStorageHelper

MAX_FILE_LIST = 1024

class ListCosPrivate(BaseCommand):
    def usage(self) -> str:
        return "list cos private"

    def description(self) -> str:
        return "List all private files in cos."

    def path(self) -> list[str]:
        return ["list", "cos", "private"]

    def execute(self, args: list[str], state: CommandState) -> None:
        userid = state["userid"]
        db_helper = DBStorageHelper()
        files = db_helper.list_files_by_user(userid, 0, 0, MAX_FILE_LIST)
        for file in files:
            output_result(f"{file.file_id:<32} | {file.file_name:<64} | {file.file_path}")
