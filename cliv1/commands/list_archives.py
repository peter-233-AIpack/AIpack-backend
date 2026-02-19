from typing import Any

from cliv1.base_command import BaseCommand, output_result, CommandState
from utils.helpers.db_storage_helper import DBStorageHelper


class ListArchives(BaseCommand):
    def usage(self) -> str:
        return "list archives <request_id>"

    def description(self) -> str:
        return "list archives for a request id"

    def path(self) -> list[str]:
        return ["list", "archives"]

    def execute(self, args: list[str], state: CommandState) -> None:
        if len(args) != 1:
            output_result("Usage: list archives <request_id>")
            return

        request_id = args[0]
        userid = state['userid']
        db_helper = DBStorageHelper()
        archives = db_helper.list_archives_by_request_id(userid, request_id)

        all_requestids = {archive.request_id for archive in archives}
        if len(all_requestids) == 0:
            output_result(f"Request id {request_id} unable to find in your request.")
            return
        elif len(all_requestids) > 1:
            output_result(f"Request id {request_id} has multiple matches, try use longer request id prefix.")
            return
        else:
            output_result(f"Archives Info for RequestID={all_requestids.pop()}")
            output_result(f"{'Archive ID':<40} {'AI Name':<30} {'File Name':<50} {'Creation Time'}")
            output_result("-" * 150)
            for archive in archives:
                time_str = archive.created_at.strftime('%Y-%m-%d %H:%M:%S')
                output_result(f"{archive.archive_id:<40} {archive.ai_name:<30} {archive.file_name:<50} {time_str}")

