"""List requests command."""
from cliv2.base_command import BaseCommand
from cliv2.api_client import APIClient


class ListRequestIDs(BaseCommand):
    """List all requests for current user."""
    
    def name(self) -> str:
        return "list-requests"
    
    def description(self) -> str:
        return "List all requests for current user"
    
    def add_arguments(self, parser):
        pass
    
    def execute(self, api_client: APIClient, args) -> str:
        if not api_client.is_logged_in():
            raise PermissionError("Authentication required. Please login first.")
        
        response = api_client.request("GET", "/requests/")
        requests = response.get("data", [])
        
        if not requests:
            return "No requests found"
        
        status_map = {0: "PENDING", 1: "RUNNING", 2: "COMPLETED", 3: "FAILED"}
        
        lines = [f"Requests ({len(requests)} total):", "=" * 120]
        lines.append(f"{'ID':<8} {'Request ID':<40} {'Status':<12} {'AI Name':<25} {'Created At':<20}")
        lines.append("-" * 120)
        
        for req in requests:
            req_id = req.get("id", "N/A")
            request_uuid = req.get("request_id", "Unknown")[:38]
            status_code = req.get("status", 0)
            status = status_map.get(status_code, f"UNKNOWN({status_code})")
            ai_name = req.get("begin_ainame", "N/A")[:23]
            created = req.get("created_at", "")[:19]
            lines.append(f"{req_id:<8} {request_uuid:<40} {status:<12} {ai_name:<25} {created:<20}")
        
        lines.append("=" * 120)
        return "\n".join(lines)
