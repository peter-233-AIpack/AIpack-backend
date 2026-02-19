"""List archives command."""
from cliv2.base_command import BaseCommand
from cliv2.api_client import APIClient


class ListArchives(BaseCommand):
    """List archives by request ID."""
    
    def name(self) -> str:
        return "list-archives"
    
    def description(self) -> str:
        return "List all archives for a specific request"
    
    def add_arguments(self, parser):
        parser.add_argument('request_id', help='Request ID (UUID)')
    
    def execute(self, api_client: APIClient, args) -> str:
        if not api_client.is_logged_in():
            raise PermissionError("Authentication required. Please login first.")
        
        response = api_client.request(
            "GET",
            "/agents/archives",
            params={"request_id": args.request_id}
        )
        archives = response.get("data", [])
        
        if not archives:
            return f"No archives found for request: {args.request_id}"
        
        lines = [f"Archives for request {args.request_id} ({len(archives)} total):", "=" * 110]
        lines.append(f"{'ID':<8} {'Name':<30} {'Path':<40} {'Created At':<20}")
        lines.append("-" * 110)
        
        for archive in archives:
            if not archive.get("is_deleted"):
                archive_id = archive.get("archive_id", "N/A")
                name = archive.get("file_name", "Unknown")[:28]
                path = archive.get("file_path", "")[:38]
                created = archive.get("created_at", "")[:19]
                lines.append(f"{archive_id:<8} {name:<30} {path:<40} {created:<20}")
        
        lines.append("=" * 110)
        return "\n".join(lines)
