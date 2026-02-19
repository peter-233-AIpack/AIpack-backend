"""Check state command."""
from cliv2.base_command import BaseCommand
from cliv2.api_client import APIClient


class CheckState(BaseCommand):
    """Check current session state."""
    
    def name(self) -> str:
        return "state"
    
    def description(self) -> str:
        return "Check current authentication state"
    
    def add_arguments(self, parser):
        pass
    
    def execute(self, api_client: APIClient, args) -> str:
        if api_client.is_logged_in():
            token = api_client.access_token
            masked = token[:10] + "..." + token[-10:] if len(token) > 20 else token
            return f"Authenticated\nToken: {masked}\nStatus: Logged in"
        else:
            return "Not authenticated\nStatus: Logged out"
