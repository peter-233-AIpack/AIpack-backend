import os
from typing import Any

from cliv1.base_command import BaseCommand, output_result, CommandState
from utils.helpers.db_storage_helper import DBStorageHelper
from utils.helpers.cos_storage_helper import CosStorageHelper, CosStorageType, TencentCloudRegion


class DownloadArchives(BaseCommand):
    def usage(self) -> str:
        return "download archives <archive_id> <local_directory>"

    def description(self) -> str:
        return "download archive file from COS to local directory"

    def path(self) -> list[str]:
        return ["download", "archives"]

    def execute(self, args: list[str], state: CommandState) -> None:
        if len(args) != 2:
            output_result("Usage: download archives <archive_id> <local_directory>")
            return

        archive_id = args[0]
        local_dir = args[1]
        userid = state['userid']

        # Get archive info from database
        db_helper = DBStorageHelper()
        archive = db_helper.get_archive_by_id(archive_id)

        if not archive:
            output_result(f"No archive found with id: {archive_id}")
            return

        # Verify ownership
        if archive.user_id != userid:
            output_result(f"Archive id {archive_id} doesn't seem belongs to you.")
            return

        # Ensure local directory exists
        os.makedirs(local_dir, exist_ok=True)
        local_file_path = os.path.join(local_dir, archive.file_name)

        # Load file from COS
        cos_helper = CosStorageHelper(TencentCloudRegion.AP_BEIJING)
        file_content = cos_helper.load(
            type=CosStorageType.ARCHIVE,
            userid=archive.user_id,
            ainame=archive.ai_name,
            filename=archive.file_path
        )

        # Save to local directory
        with open(local_file_path, 'wb') as f:
            f.write(file_content)

        output_result(f"Successfully downloaded archive id={archive_id} to: {local_file_path}")
