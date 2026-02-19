"""List COS private files command."""
from cliv2.base_command import BaseCommand
from cliv2.api_client import APIClient


class ListCosPrivate(BaseCommand):
    """List private COS files."""
    
    def name(self) -> str:
        return "list-cos-private"
    
    def description(self) -> str:
        return "List all private COS files for current user"
    
    def add_arguments(self, parser):
        pass
    
    def execute(self, api_client: APIClient, args) -> str:
        if not api_client.is_logged_in():
            raise PermissionError("Authentication required. Please login first.")
        
        response = api_client.request("GET", "/files/private")
        files = response.get("data", [])
        
        if not files:
            return "No private files found"
        
        lines = [f"Private files ({len(files)} total):", "=" * 100]
        lines.append(f"{'ID':<8} {'Name':<30} {'Path':<40} {'Created At':<20}")
        lines.append("-" * 100)
        
        for file in files:
            if not file.get("is_deleted"):
                file_id = file.get("file_id", "N/A")
                name = file.get("file_name", "Unknown")[:28]
                path = file.get("file_path", "")[:38]
                created = file.get("created_at", "")[:19]
                lines.append(f"{file_id:<8} {name:<30} {path:<40} {created:<20}")
        
        lines.append("=" * 100)
        return "\n".join(lines)
