"""Token storage module for CLI v2.

Stores JWT tokens persistently in a config file so login status
is remembered across CLI sessions.
"""
import json
import os
from pathlib import Path
from typing import Optional


class TokenStorage:
    """Handles persistent storage of authentication tokens.
    
    Stores tokens in ~/.aipack/config.json.
    File permissions are set to be readable only by the owner (600 on Unix).
    """
    
    def __init__(self):
        # Store in ~/.aipack/config.json
        self.config_dir = Path.home() / ".aipack"
        self.config_file = self.config_dir / "config.json"
        self._token: Optional[str] = None
        self._load()
    
    def _load(self) -> None:
        """Load token from config file if it exists."""
        if self.config_file.exists():
            try:
                with open(self.config_file, 'r') as f:
                    config = json.load(f)
                    self._token = config.get("access_token")
            except (json.JSONDecodeError, IOError):
                self._token = None
    
    def _save(self) -> None:
        """Save token to config file with secure permissions."""
        # Create config directory if it doesn't exist
        self.config_dir.mkdir(parents=True, exist_ok=True)
        
        # Write config
        config = {"access_token": self._token}
        with open(self.config_file, 'w') as f:
            json.dump(config, f, indent=2)
        
        # Set file permissions (owner read/write only)
        # On Unix: 0o600 (rw-------)
        # On Windows: This is less strict but we do our best
        try:
            os.chmod(self.config_file, 0o600)
        except (OSError, NotImplementedError):
            # Windows doesn't support Unix-style permissions the same way
            pass
    
    def get_token(self) -> Optional[str]:
        """Get the stored access token.
        
        Returns:
            The access token if available, None otherwise
        """
        return self._token
    
    def set_token(self, token: str) -> None:
        """Store a new access token.
        
        Args:
            token: The JWT access token to store
        """
        self._token = token
        self._save()
    
    def clear_token(self) -> None:
        """Clear the stored access token (logout)."""
        self._token = None
        if self.config_file.exists():
            try:
                self.config_file.unlink()
            except OSError:
                pass
    
    def is_logged_in(self) -> bool:
        """Check if there's a valid token stored.
        
        Returns:
            True if a token exists, False otherwise
        """
        return self._token is not None
