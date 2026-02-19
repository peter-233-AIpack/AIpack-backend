"""Base command class for CLI v2."""
from abc import ABC, abstractmethod
from typing import List, Optional
from cliv2.api_client import APIClient


class BaseCommand(ABC):
    """Abstract base class for all CLI commands.
    
    All commands must implement:
    - name(): Return command name
    - execute(): Execute the command and return result string
    - get_parser(): Return argparse subparser configuration
    """
    
    @abstractmethod
    def name(self) -> str:
        """Return command name (single word, no spaces).
        
        Example: "login", "list-archives"
        """
        pass
    
    @abstractmethod
    def description(self) -> str:
        """Return command description for help."""
        pass
    
    @abstractmethod
    def execute(self, api_client: APIClient, args) -> str:
        """Execute the command and return result string.
        
        Args:
            api_client: API client instance
            args: Parsed arguments from argparse
            
        Returns:
            Result message as string
            
        Raises:
            ValueError: If arguments are invalid
            APIError: If API request fails
            PermissionError: If authentication required
        """
        pass
    
    @abstractmethod
    def add_arguments(self, parser):
        """Add arguments to argparse subparser.
        
        Args:
            parser: argparse.ArgumentParser instance
        """
        pass
