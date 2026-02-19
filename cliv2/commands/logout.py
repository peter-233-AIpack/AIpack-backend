"""Logout command."""
from cliv2.base_command import BaseCommand
from cliv2.api_client import APIClient


class Logout(BaseCommand):
    """Logout command to clear authentication."""
    
    def name(self) -> str:
        return "logout"
    
    def description(self) -> str:
        return "Logout and clear access token"
    
    def add_arguments(self, parser):
        pass
    
    def execute(self, api_client: APIClient, args) -> str:
        api_client.clear_token()
        return "Logged out successfully"
