"""Login command."""
from cliv2.base_command import BaseCommand
from cliv2.api_client import APIClient


class Login(BaseCommand):
    """Login command to authenticate user."""
    
    def name(self) -> str:
        return "login"
    
    def description(self) -> str:
        return "Authenticate with email and password"
    
    def add_arguments(self, parser):
        parser.add_argument('email', help='User email')
        parser.add_argument('password', help='User password')
    
    def execute(self, api_client: APIClient, args) -> str:
        response = api_client.request(
            "POST",
            "/auth/login",
            auth=False,
            json={"email": args.email, "password": args.password}
        )
        
        data = response.get("data", {})
        token = data.get("access_token")
        
        if not token:
            raise ValueError("Login failed: no access token received")
        
        api_client.set_token(token)
        
        return f"Login successful!\nToken: {token[:20]}..."
