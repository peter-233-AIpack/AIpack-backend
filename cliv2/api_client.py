"""API Client - Minimal HTTP client for FastAPI server."""
import os
from pathlib import Path

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from cliv2.token_storage import TokenStorage


class APIError(Exception):
    """Exception raised for API errors."""
    def __init__(self, message: str, code: int = 500):
        self.message = message
        self.code = code
        super().__init__(self.message)


def _get_cert_path() -> Path:
    """Get the path to the CA certificate."""
    # Get the path relative to the cliv2 module
    cert_path = Path(__file__).parent.parent / "resources" / "certificates" / "rootCA.crt"
    if not cert_path.exists():
        # Fallback to resources directory in current working directory
        cert_path = Path.cwd() / "resources" / "certificates" / "rootCA.crt"
    return cert_path


class APIClient:
    """Minimal HTTP client for communicating with the FastAPI server.
    
    This client only handles sending/receiving HTTP requests.
    All business logic is handled by command classes.
    
    Tokens are persisted to disk for session continuity.
    Uses a custom session with certificate verification.
    """
    
    def __init__(self, base_url: str = "https://localhost:8000"):
        self.base_url = base_url.rstrip("/")
        self.api_prefix = "/api"
        self._storage = TokenStorage()
        # Load token from storage on initialization
        self._token = self._storage.get_token()
        
        # Create custom session with certificate trust
        self._session = self._create_session()
    
    def _create_session(self) -> requests.Session:
        """Create a requests session with certificate trust and retry logic."""
        session = requests.Session()
        
        # Configure retry strategy
        retry_strategy = Retry(
            total=3,
            backoff_factor=0.5,
            status_forcelist=[500, 502, 503, 504],
        )
        adapter = HTTPAdapter(max_retries=retry_strategy)
        session.mount("http://", adapter)
        session.mount("https://", adapter)
        
        # Get certificate path
        cert_path = _get_cert_path()
        
        # Configure session with certificate
        if cert_path.exists():
            session.verify = str(cert_path)
        else:
            # If certificate not found, log warning but continue
            import warnings
            warnings.warn(f"Certificate not found at {cert_path}, SSL verification disabled")
            session.verify = False
        
        return session
    
    @property
    def access_token(self) -> str | None:
        """Get the current access token (from memory or storage)."""
        return self._token
    
    def set_token(self, token: str):
        """Set the JWT access token and persist it."""
        self._token = token
        self._storage.set_token(token)
        
    def clear_token(self):
        """Clear the JWT access token from memory and storage."""
        self._token = None
        self._storage.clear_token()
        
    def is_logged_in(self) -> bool:
        """Check if user is currently logged in."""
        return self._token is not None
        
    def request(
        self, 
        method: str, 
        endpoint: str, 
        auth: bool = True,
        json: dict | None = None,
        params: dict | None = None
    ) -> dict:
        """Make an HTTP request to the API.
        
        Args:
            method: HTTP method (GET, POST, DELETE)
            endpoint: API endpoint path (e.g., "/auth/login")
            auth: Whether to include authentication header
            json: JSON body for POST requests
            params: Query parameters for GET requests
            
        Returns:
            API response as dictionary
            
        Raises:
            APIError: If the API returns an error response
        """
        url = f"{self.base_url}{self.api_prefix}{endpoint}"
        headers = {"Content-Type": "application/json"}
        
        if auth and self._token:
            headers["Authorization"] = f"Bearer {self._token}"
        
        try:
            if method == "GET":
                response = self._session.get(url, headers=headers, params=params, timeout=30)
            elif method == "POST":
                response = self._session.post(url, headers=headers, json=json, timeout=30)
            elif method == "DELETE":
                response = self._session.delete(url, headers=headers, timeout=30)
            else:
                raise ValueError(f"Unsupported HTTP method: {method}")
            
            response.raise_for_status()
            result = response.json()
            print(result)
            
            # Check API response code
            if result.get("code") != 200:
                error_msg = result.get("message", "Unknown error")
                # Handle token expiration
                if result.get("code") == 428:
                    self.clear_token()
                    raise APIError("Token expired or invalid. Please login again.", 428)
                raise APIError(error_msg, result.get("code", 500))
            
            return result
            
        except requests.exceptions.RequestException as e:
            raise APIError(f"Request failed: {str(e)}", 500)
    
    def download_file(self, url: str, local_path: str) -> None:
        """Download a file from a URL to local path.
        
        Args:
            url: Download URL (presigned)
            local_path: Local file path to save
        """
        # For download URLs, we typically don't need cert verification
        # since they're presigned URLs from cloud storage
        response = self._session.get(url, stream=True, timeout=300)
        response.raise_for_status()
        
        with open(local_path, 'wb') as f:
            for chunk in response.iter_content(chunk_size=8192):
                f.write(chunk)
    
    def close(self):
        """Close the session."""
        self._session.close()
