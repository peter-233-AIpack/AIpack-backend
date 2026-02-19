"""Download archives command."""
import os
from cliv2.base_command import BaseCommand
from cliv2.api_client import APIClient


class DownloadArchives(BaseCommand):
    """Download archive to local directory."""
    
    def name(self) -> str:
        return "download-archives"
    
    def description(self) -> str:
        return "Download an archive to a local directory"
    
    def add_arguments(self, parser):
        parser.add_argument('archive_id', help='Archive ID')
        parser.add_argument('local_directory', help='Local directory to save file')
    
    def execute(self, api_client: APIClient, args) -> str:
        if not api_client.is_logged_in():
            raise PermissionError("Authentication required. Please login first.")
        
        # Ensure directory exists
        if not os.path.exists(args.local_directory):
            os.makedirs(args.local_directory, exist_ok=True)
        
        if not os.path.isdir(args.local_directory):
            raise ValueError(f"{args.local_directory} is not a directory")
        
        # Get download URL
        response = api_client.request("GET", f"/downloads/archives/{args.archive_id}")
        data = response.get("data", {})
        download_url = data.get("download_url")
        
        if not download_url:
            raise ValueError("Failed to get download URL")
        
        # Download file
        filename = f"archive_{args.archive_id}.zip"
        local_path = os.path.join(args.local_directory, filename)
        api_client.download_file(download_url, local_path)
        
        return f"Archive downloaded successfully to: {local_path}"
