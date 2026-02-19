import os.path
from typing import Any
import uuid
from urllib.parse import urlparse

import requests
from rich.progress import Progress, TextColumn, BarColumn, DownloadColumn, TransferSpeedColumn, TaskProgressColumn

from cliv1.base_command import BaseCommand, output_result, CommandState
from utils.const import KB
from utils.helpers.cos_storage_helper import CosStorageHelper, CosStorageType, TencentCloudRegion
from utils.helpers.db_storage_helper import DBStorageHelper, Bool
from utils.utils import parse_filepath, get_uuid, settings, safe_remove_local

tmp_root = settings.tmp_root


class UploadCOSPrivate(BaseCommand):
    def path(self) -> list[str]:
        return ["upload", "cos", "private"]

    def usage(self) -> str:
        return "upload cos private <file_path>"

    def description(self) -> str:
        return "Upload a file to the private COS bucket, the file_path arg can be either URL or local_path"

    def execute(self, args: list[str], state: CommandState) -> None:
        if len(args) != 1:
            output_result(f"Usage: {self.usage()}")
            return
        filepath = args[0]

        # 解析filepath
        origin_filename, cos_filename = None, None
        local_data_path = None
        remove_later = False
        parsed_url = urlparse(filepath)
        if parsed_url.scheme in ('http', 'https', 'ftp', 's3'):
            resp = requests.get(filepath)
            if resp.status_code != 200:
                output_result(f"Failed to download {filepath}, status_code={resp.status_code}")
                return
            path = parsed_url.path
            _, basename, suffix = parse_filepath(path)
            origin_filename = f"{basename}{suffix}"
            cos_filename = f"{get_uuid()}{suffix}"

            tmp_filename = f"{get_uuid()}.tmp"
            tmp_filepath = os.path.join(tmp_root, tmp_filename)
            buffer_size = 8 * KB
            with requests.get(filepath, stream=True) as r:
                r.raise_for_status()
                with open(tmp_filepath, "wb") as f:
                    for chunk in r.iter_content(chunk_size=buffer_size):
                        f.write(chunk)
            remove_later = True
            local_data_path = tmp_filepath
        else:
            _, basename, suffix = parse_filepath(filepath)
            origin_filename = f"{basename}{suffix}"
            cos_filename = f"{get_uuid()}{suffix}"
            local_data_path = filepath
            remove_later = False

        # 开始存储
        userid = state["userid"]
        cos_helper = CosStorageHelper(region=TencentCloudRegion.AP_BEIJING)
        db_helper = DBStorageHelper()

        with Progress(
            TextColumn("[progress.description]{task.description}"), # Task name
            BarColumn(),                                            # The visual bar
            DownloadColumn(),                                       # Displays "5.0/10.0 GB"
            TaskProgressColumn(),                                   # Displays "50%"
            TransferSpeedColumn(),                                  # Displays "12.5 MB/s"
        ) as progress:
            task = progress.add_task("[cyan]Uploading...")
            def update_pb_callback(uploaded: int, total: int):
                progress.update(task, completed=uploaded, total=total)
            cos_helper.store(CosStorageType.PRIVATE, userid, None, cos_filename, data_local_path=local_data_path, callback=update_pb_callback)
        output_result(
            f"Uploaded {filepath} to cos://{CosStorageType.PRIVATE.value}/{userid}/{cos_filename} successfully.")

        file = db_helper.create_file(userid, origin_filename, cos_filename, Bool.FALSE.value)
        output_result(
            f"Created file record in DB for {filepath} with id={file.file_id}, filename={origin_filename}, filepath={cos_filename}.")

        if remove_later:
            safe_remove_local(tmp_root, local_data_path)
