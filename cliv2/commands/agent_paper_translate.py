"""Agent paper translate command."""
from cliv2.base_command import BaseCommand
from cliv2.api_client import APIClient


class AgentPaperTranslate(BaseCommand):
    """Run paper translation AI agent."""
    
    def name(self) -> str:
        return "agent-paper-translate"
    
    def description(self) -> str:
        return "Run AI paper translation on a PDF file"
    
    def add_arguments(self, parser):
        parser.add_argument('file_cos_id', type=int, help='COS file ID of the PDF')
    
    def execute(self, api_client: APIClient, args) -> str:
        if not api_client.is_logged_in():
            raise PermissionError("Authentication required. Please login first.")
        
        response = api_client.request(
            "POST",
            "/agents/paper-translate",
            json={"pdf_cos_id": args.file_cos_id}
        )
        
        request_id = response.get("data")
        
        if not request_id:
            raise ValueError("Failed to get request ID")
        
        return (
            f"Paper translation started!\n"
            f"Request ID: {request_id}\n"
            f"Use 'list-requests' to check status\n"
            f"Use 'list-archives {request_id}' to get output files"
        )
