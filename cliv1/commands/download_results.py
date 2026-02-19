import os
from typing import Any

from cliv1.base_command import BaseCommand, output_result, CommandState
from utils.helpers.db_storage_helper import DBStorageHelper
from utils.helpers.cos_storage_helper import CosStorageHelper, CosStorageType, TencentCloudRegion


class DownloadResults(BaseCommand):
    def usage(self) -> str:
        return "download results <result_id> <local_directory>"

    def description(self) -> str:
        return "download result file from COS to local directory"

    def path(self) -> list[str]:
        return ["download", "results"]

    def execute(self, args: list[str], state: CommandState) -> None:
        if len(args) != 2:
            output_result("Usage: download results <result_id> <local_directory>")
            return

        result_id = args[0]
        local_dir = args[1]
        userid = state['userid']

        # Get result info from database
        db_helper = DBStorageHelper()
        result = db_helper.get_result_by_id(result_id)

        if not result:
            output_result(f"No result found with id: {result_id}")
            return

        # Verify ownership
        if result.user_id != userid:
            output_result(f"Result id {result_id} doesn't seem belongs to you.")
            return

        # Ensure local directory exists
        os.makedirs(local_dir, exist_ok=True)
        local_file_path = os.path.join(local_dir, result.file_name)

        # Load file from COS
        cos_helper = CosStorageHelper(TencentCloudRegion.AP_BEIJING)
        file_content = cos_helper.load(
            type=CosStorageType.RESULT,
            userid=result.user_id,
            ainame=result.ai_name,
            filename=result.file_name
        )

        # Save to local directory
        with open(local_file_path, 'wb') as f:
            f.write(file_content)

        output_result(f"Successfully downloaded result to: {local_file_path}")
