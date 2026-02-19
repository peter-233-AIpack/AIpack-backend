#!/usr/bin/env python3
"""CLI v2 - Non-interactive command line interface for Interview Analysis API.

Usage:
    python -m cliv2.main <command> [args]

Examples:
    python -m cliv2.main login user@example.com password123
    python -m cliv2.main list-cos-private
    python -m cliv2.main list-requests
"""

import argparse
import sys
from typing import Dict, List

from cliv2.api_client import APIClient
from cliv2.base_command import BaseCommand
from cliv2.commands.login import Login
from cliv2.commands.logout import Logout
from cliv2.commands.check_state import CheckState
from cliv2.commands.upload_cos_private import UploadCOSPrivate
from cliv2.commands.upload_cos_public import UploadCOSPublic
from cliv2.commands.list_cos_private import ListCosPrivate
from cliv2.commands.delete_cos_private import DeleteCosPrivate
from cliv2.commands.delete_cos_public import DeleteCosPublic
from cliv2.commands.list_requestids import ListRequestIDs
from cliv2.commands.list_archives import ListArchives
from cliv2.commands.list_results import ListResults
from cliv2.commands.download_archives import DownloadArchives
from cliv2.commands.download_results import DownloadResults
from cliv2.commands.agent_interview_analysis import AgentInterviewAnalysis
from cliv2.commands.agent_paper_translate import AgentPaperTranslate


def create_parser(commands: Dict[str, BaseCommand]) -> argparse.ArgumentParser:
    """Create argument parser with subcommands."""
    parser = argparse.ArgumentParser(
        prog='cliv2',
        description='CLI v2 for Interview Analysis API'
    )
    
    subparsers = parser.add_subparsers(dest='command', help='Available commands')
    
    for name, command in commands.items():
        cmd_parser = subparsers.add_parser(
            name,
            help=command.description()
        )
        command.add_arguments(cmd_parser)
    
    return parser


def main():
    """Main entry point for CLI v2."""
    # Create API client
    api_client = APIClient()
    
    # Initialize all commands
    commands: Dict[str, BaseCommand] = {
        'login': Login(),
        'logout': Logout(),
        'state': CheckState(),
        'list-cos-private': ListCosPrivate(),
        'delete-cos-private': DeleteCosPrivate(),
        'delete-cos-public': DeleteCosPublic(),
        'upload-cos-private': UploadCOSPrivate(),
        'upload-cos-public': UploadCOSPublic(),
        'list-requests': ListRequestIDs(),
        'list-archives': ListArchives(),
        'list-results': ListResults(),
        'download-archives': DownloadArchives(),
        'download-results': DownloadResults(),
        'agent-interview-analysis': AgentInterviewAnalysis(),
        'agent-paper-translate': AgentPaperTranslate(),
    }
    
    # Create parser and parse arguments
    parser = create_parser(commands)
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        sys.exit(1)
    
    # Execute command
    command = commands[args.command]
    
    try:
        result = command.execute(api_client, args)
        print(result)
    except ValueError as e:
        print(f"Error: {e}")
        sys.exit(1)
    except PermissionError as e:
        print(f"Error: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
