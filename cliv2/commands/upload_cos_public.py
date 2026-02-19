"""Upload COS public command."""
import os.path
import uuid
from urllib.parse import urlparse

import requests
from rich.progress import Progress, TextColumn, BarColumn, DownloadColumn, TaskProgressColumn, TransferSpeedColumn

from cliv2.base_command import BaseCommand
from cliv2.api_client import APIClient
from utils.const import KB
from utils.helpers.cos_storage_helper import CosStorageHelper, CosStorageType, TencentCloudRegion
from utils.utils import parse_filepath, get_uuid, settings, safe_remove_local

tmp_root = settings.tmp_root


class UploadCOSPublic(BaseCommand):
    """Upload file to public (direct) COS bucket."""
    
    def name(self) -> str:
        return "upload-cos-public"
    
    def description(self) -> str:
        return "Upload file to public COS bucket. Supports local path or URL."
    
    def add_arguments(self, parser):
        parser.add_argument('file_path', help='Path to file to upload (local path or URL)')
    
    def execute(self, api_client: APIClient, args) -> str:
        if not api_client.is_logged_in():
            raise PermissionError("Authentication required. Please login first.")
        
        filepath = args.file_path
        
        origin_filename, cos_filename = None, None
        local_data_path = None
        remove_later = False
        
        parsed_url = urlparse(filepath)
        if parsed_url.scheme in ('http', 'https', 'ftp', 's3'):
            resp = requests.get(filepath)
            if resp.status_code != 200:
                raise ValueError(f"Failed to download {filepath}, status_code={resp.status_code}")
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

        response = api_client.request(
            "GET",
            "/files/upload/permission",
            params={"filename": origin_filename, "is_public": True}
        )
        
        permission = response.get("data", {})
        secret_id = permission.get("secret_id")
        secret_key = permission.get("secret_key")
        token = permission.get("token")
        key = permission.get("key")
        
        if not all([secret_id, secret_key, token, key]):
            raise ValueError("Failed to get upload permission from server")
        
        cos_helper = CosStorageHelper(
            region=TencentCloudRegion.AP_BEIJING,
            secret_id=secret_id,
            secret_key=secret_key,
            token=token
        )

        with Progress(
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            DownloadColumn(),
            TaskProgressColumn(),
            TransferSpeedColumn(),
        ) as progress:
            task = progress.add_task("[cyan]Uploading to public COS...")
            def update_pb_callback(uploaded: int, total: int):
                progress.update(task, completed=uploaded, total=total)
            
            cos_helper.store(
                CosStorageType.DIRECT,
                None,
                None,
                key,
                data_local_path=local_data_path,
                callback=update_pb_callback
            )
        
        access_url = cos_helper.get_direct_url(key)
        result = f"Uploaded {filepath} to cos://{CosStorageType.DIRECT.value}/{key} successfully.\nAccess URL: {access_url}"
        
        if remove_later:
            safe_remove_local(tmp_root, local_data_path)
        
        return result
