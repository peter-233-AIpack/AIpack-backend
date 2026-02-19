"""Agent interview analysis command."""
from cliv2.base_command import BaseCommand
from cliv2.api_client import APIClient


class AgentInterviewAnalysis(BaseCommand):
    """Run interview analysis AI agent."""
    
    def name(self) -> str:
        return "agent-interview-analysis"
    
    def description(self) -> str:
        return "Run AI interview analysis on an audio file"
    
    def add_arguments(self, parser):
        parser.add_argument('file_cos_id', type=int, help='COS file ID of the audio recording')
    
    def execute(self, api_client: APIClient, args) -> str:
        if not api_client.is_logged_in():
            raise PermissionError("Authentication required. Please login first.")
        
        response = api_client.request(
            "POST",
            "/agents/interview-analysis",
            json={"record_cos_id": args.file_cos_id}
        )
        
        data = response.get("data", {})
        request_id = data.get("id") if isinstance(data, dict) else data
        
        if not request_id:
            raise ValueError("Failed to get request ID")
        
        return (
            f"Interview analysis started!\n"
            f"Request ID: {request_id}\n"
            f"Use 'list-requests' to check status\n"
            f"Use 'list-archives {request_id}' to get output files"
        )
