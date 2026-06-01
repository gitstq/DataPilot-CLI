"""
Main CLI argument parser for DataPilot-CLI.

Provides the command-line interface with subcommands for
querying, connecting, exporting, and managing databases.
"""

from __future__ import annotations

import argparse
import sys
from typing import List, Optional

from datapilot_cli import __version__


def build_parser() -> argparse.ArgumentParser:
    """Build the main argument parser with all subcommands.

    Returns:
        Configured ArgumentParser instance.
    """
    parser = argparse.ArgumentParser(
        prog="datapilot",
        description="DataPilot-CLI - Lightweight terminal multi-database management engine",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  datapilot                              Launch interactive TUI mode
  datapilot query -d sqlite:///test.db -q "SELECT * FROM users"
  datapilot connect -d sqlite:///test.db
  datapilot list                          List saved connections
  datapilot export -f csv -o output.csv -d sqlite:///test.db -q "SELECT * FROM t"
  datapilot info -d sqlite:///test.db

Connection Strings:
  sqlite:///path/to/database.db           SQLite file database
  :memory:                               In-memory SQLite database
        """,
    )

    parser.add_argument(
        "--version", "-v",
        action="version",
        version=f"DataPilot-CLI {__version__}",
    )

    subparsers = parser.add_subparsers(
        dest="command",
        help="Available commands",
    )

    # Interactive mode (default, no arguments)
    # This is handled by the main function when command is None

    # Query subcommand
    query_parser = subparsers.add_parser(
        "query",
        help="Execute a SQL query",
        description="Execute a single SQL query against a database.",
    )
    query_parser.add_argument(
        "-d", "--database",
        required=True,
        help="Database connection string (e.g., sqlite:///path/to/db.db)",
    )
    query_parser.add_argument(
        "-q", "--query",
        required=True,
        help="SQL query to execute",
    )
    query_parser.add_argument(
        "-f", "--format",
        choices=["table", "json", "csv"],
        default="table",
        help="Output format (default: table)",
    )
    query_parser.add_argument(
        "-o", "--output",
        help="Output file path (optional, prints to stdout if not specified)",
    )
    query_parser.add_argument(
        "--no-header",
        action="store_true",
        help="Omit column headers in CSV output",
    )

    # Connect subcommand
    connect_parser = subparsers.add_parser(
        "connect",
        help="Connect to a database",
        description="Connect to a database and optionally save the profile.",
    )
    connect_parser.add_argument(
        "-d", "--database",
        required=True,
        help="Database connection string",
    )
    connect_parser.add_argument(
        "-n", "--name",
        help="Profile name to save this connection as",
    )
    connect_parser.add_argument(
        "--save",
        action="store_true",
        help="Save this connection as a profile",
    )

    # List subcommand
    list_parser = subparsers.add_parser(
        "list",
        help="List saved connection profiles",
        description="Display all saved database connection profiles.",
    )
    list_parser.add_argument(
        "--verbose",
        action="store_true",
        help="Show detailed profile information",
    )

    # Export subcommand
    export_parser = subparsers.add_parser(
        "export",
        help="Export query results to a file",
        description="Execute a query and export results to CSV or JSON.",
    )
    export_parser.add_argument(
        "-f", "--format",
        choices=["csv", "json"],
        required=True,
        help="Export format",
    )
    export_parser.add_argument(
        "-o", "--output",
        required=True,
        help="Output file path",
    )
    export_parser.add_argument(
        "-d", "--database",
        required=True,
        help="Database connection string",
    )
    export_parser.add_argument(
        "-q", "--query",
        required=True,
        help="SQL query to execute",
    )

    # Info subcommand
    info_parser = subparsers.add_parser(
        "info",
        help="Show database information",
        description="Display information about a database.",
    )
    info_parser.add_argument(
        "-d", "--database",
        required=True,
        help="Database connection string",
    )

    return parser


def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    """Parse command-line arguments.

    Args:
        argv: Argument list. Defaults to sys.argv[1:].

    Returns:
        Parsed namespace.
    """
    parser = build_parser()
    return parser.parse_args(argv)
