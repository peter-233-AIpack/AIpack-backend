from datetime import datetime
from typing import Any

from cliv1.base_command import BaseCommand, output_result, CommandState
from utils.helpers.db_storage_helper import DBStorageHelper, RequestStatus


class ListRequestIDs(BaseCommand):
    def usage(self) -> str:
        return "list rids"

    def description(self) -> str:
        return "list request ids from a userid"

    def path(self) -> list[str]:
        return ["list", "rids"]

    def execute(self, args: list[str], state: CommandState) -> None:
        db_helper = DBStorageHelper()
        userid = state["userid"]

        requests = db_helper.list_requests_by_user(userid)

        status_map = {status.value: status.name for status in RequestStatus}

        output_result(f"{'Request ID':<40} {'AI Name':<30} {'Status':<15} {'Creation Time'}")
        output_result("-" * 120)

        if requests:
            for request in requests:
                time_str = request.created_at.strftime('%Y-%m-%d %H:%M:%S')
                status_text = status_map.get(request.status, "UNKNOWN")
                ainame = request.begin_ainame if request.begin_ainame else ""
                output_result(f"{request.request_id:<40} {ainame:<30} {status_text:<15} {time_str}")
        else:
            output_result("No requests found for this user.")
