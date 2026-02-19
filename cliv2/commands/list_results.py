"""List results command."""
from cliv2.base_command import BaseCommand
from cliv2.api_client import APIClient


class ListResults(BaseCommand):
    """List results by request ID."""
    
    def name(self) -> str:
        return "list-results"
    
    def description(self) -> str:
        return "List all results for a specific request"
    
    def add_arguments(self, parser):
        parser.add_argument('request_id', help='Request ID (UUID)')
    
    def execute(self, api_client: APIClient, args) -> str:
        if not api_client.is_logged_in():
            raise PermissionError("Authentication required. Please login first.")
        
        response = api_client.request(
            "GET",
            "/agents/results",
            params={"request_id": args.request_id}
        )
        results = response.get("data", [])
        
        if not results:
            return f"No results found for request: {args.request_id}"
        
        lines = [f"Results for request {args.request_id} ({len(results)} total):", "=" * 110]
        lines.append(f"{'ID':<8} {'Name':<30} {'Path':<40} {'Created At':<20}")
        lines.append("-" * 110)
        
        for result in results:
            if not result.get("is_deleted"):
                result_id = result.get("result_id", "N/A")
                name = result.get("file_name", "Unknown")[:28]
                path = result.get("file_path", "")[:38]
                created = result.get("created_at", "")[:19]
                lines.append(f"{result_id:<8} {name:<30} {path:<40} {created:<20}")
        
        lines.append("=" * 110)
        return "\n".join(lines)
