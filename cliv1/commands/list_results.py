from typing import Any

from cliv1.base_command import BaseCommand, output_result, CommandState
from utils.helpers.db_storage_helper import DBStorageHelper


class ListResults(BaseCommand):
    def usage(self) -> str:
        return "list results <request_id>"

    def description(self) -> str:
        return "list results for a request id"

    def path(self) -> list[str]:
        return ["list", "results"]

    def execute(self, args: list[str], state: CommandState) -> None:
        if len(args) != 1:
            output_result("Usage: list results <request_id>")
            return

        request_id = args[0]
        userid = state['userid']
        db_helper = DBStorageHelper()
        results = db_helper.list_results_by_request_id(userid, request_id)

        all_requestids = {result.request_id for result in results}
        if len(all_requestids) == 0:
            output_result(f"Request id {request_id} unable to find in your request.")
            return
        elif len(all_requestids) > 1:
            output_result(f"Request id {request_id} has multiple matches, try use longer request id prefix.")
            return
        else:
            output_result(f"Results Info for RequestID={all_requestids.pop()}")
            output_result(f"{'Result ID':<40} {'AI Name':<30} {'File Name':<50} {'Creation Time'}")
            output_result("-" * 180)
            for result in results:
                time_str = result.created_at.strftime('%Y-%m-%d %H:%M:%S')
                output_result(f"{result.result_id:<40} {result.ai_name:<30} {result.file_name:<50} {time_str}")
