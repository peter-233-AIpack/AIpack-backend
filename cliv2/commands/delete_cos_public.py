"""Delete COS public command."""
from cliv2.base_command import BaseCommand
from cliv2.api_client import APIClient


class DeleteCosPublic(BaseCommand):
    """Delete public COS file."""
    
    def name(self) -> str:
        return "delete-cos-public"
    
    def description(self) -> str:
        return "Soft delete a public COS file"
    
    def add_arguments(self, parser):
        parser.add_argument('file_id', type=int, help='File ID to delete')
    
    def execute(self, api_client: APIClient, args) -> str:
        if not api_client.is_logged_in():
            raise PermissionError("Authentication required. Please login first.")
        
        response = api_client.request("DELETE", f"/files/public/{args.file_id}")
        result = response.get("data", "File deleted successfully")
        return f"Success: {result}"
