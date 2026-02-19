from typing import Any

from cliv1.base_command import BaseCommand, output_result, CommandState
from utils.helpers.db_storage_helper import DBStorageHelper


class DeleteCosPrivate(BaseCommand):
    def path(self) -> list[str]:
        return ["delete", "cos", "private"]

    def usage(self) -> str:
        return "delete cos private <file_id>"

    def description(self) -> str:
        return "Soft delete a private file in cos bucket."

    def execute(self, args: list[str], state: CommandState) -> None:
        if len(args) != 1:
            output_result(f"Usage: {self.usage()}")
            return
        try:
            file_id = int(args[0])
        except ValueError:
            output_result(f"Invalid file_id: {args[0]}")
            return

        userid = state["userid"]
        db_helper = DBStorageHelper()
        file = db_helper.get_file_by_id(file_id)
        if not file:
            output_result(f"File {file_id} not found.")
            return
        if file.user_id != userid or file.is_public != 0:
            output_result(f"Unauthorized or file is not private.")
            return

        success = db_helper.soft_delete_file(file_id)
        if success:
            output_result(f"File {file_id} soft deleted successfully.")
        else:
            output_result(f"Failed to soft delete file {file_id}.")
