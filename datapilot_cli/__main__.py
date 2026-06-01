"""
Entry point for DataPilot-CLI.

Run with: python -m datapilot_cli
"""

from __future__ import annotations

import sys

from datapilot_cli.cli import parse_args
from datapilot_cli.core.connection import ConnectionManager, ConnectionProfile
from datapilot_cli.core.executor import QueryExecutor
from datapilot_cli.core.formatter import ResultFormatter
from datapilot_cli.core.history import HistoryManager
from datapilot_cli.tui.dashboard import Dashboard
from datapilot_cli.utils.logger import Logger


def main(argv: list = None) -> int:
    """Main entry point for DataPilot-CLI.

    Args:
        argv: Command-line arguments. Defaults to sys.argv[1:].

    Returns:
        Exit code (0 for success, non-zero for errors).
    """
    logger = Logger()
    args = parse_args(argv)

    try:
        return _dispatch_command(args, logger)
    except KeyboardInterrupt:
        print("\nInterrupted.")
        return 130
    except Exception as exc:
        logger.error(f"Unexpected error: {exc}")
        print(f"Error: {exc}", file=sys.stderr)
        return 1


def _dispatch_command(args: object, logger: Logger) -> int:
    """Dispatch to the appropriate command handler.

    Args:
        args: Parsed arguments namespace.
        logger: Logger instance.

    Returns:
        Exit code.
    """
    command = getattr(args, "command", None)

    if command is None or command == "":
        # Launch interactive TUI mode
        return _cmd_interactive(logger)
    elif command == "query":
        return _cmd_query(args, logger)
    elif command == "connect":
        return _cmd_connect(args, logger)
    elif command == "list":
        return _cmd_list(args, logger)
    elif command == "export":
        return _cmd_export(args, logger)
    elif command == "info":
        return _cmd_info(args, logger)
    else:
        print(f"Unknown command: {command}", file=sys.stderr)
        return 1


def _cmd_interactive(logger: Logger) -> int:
    """Launch the interactive TUI dashboard.

    Args:
        logger: Logger instance.

    Returns:
        Exit code.
    """
    conn_mgr = ConnectionManager()
    history_mgr = HistoryManager()
    dashboard = Dashboard(
        connection_manager=conn_mgr,
        history_manager=history_mgr,
    )
    dashboard.run()
    return 0


def _cmd_query(args: object, logger: Logger) -> int:
    """Execute a single query and display results.

    Args:
        args: Parsed arguments with database, query, format, output.
        logger: Logger instance.

    Returns:
        Exit code.
    """
    conn_mgr = ConnectionManager()
    history_mgr = HistoryManager()

    try:
        driver = conn_mgr.connect(getattr(args, "database", ""))
    except Exception as exc:
        print(f"Connection failed: {exc}", file=sys.stderr)
        return 1

    executor = QueryExecutor(driver=driver, history_manager=history_mgr)
    result = executor.execute(getattr(args, "query", ""))

    formatter = ResultFormatter()
    fmt = getattr(args, "format", "table")
    output = formatter.format(result, fmt)

    output_path = getattr(args, "output", None)
    if output_path:
        try:
            with open(output_path, "w", encoding="utf-8") as f:
                f.write(output)
            print(f"Results written to {output_path}")
        except OSError as exc:
            print(f"Failed to write output: {exc}", file=sys.stderr)
            return 1
    else:
        print(output)
        print(f"\n{formatter.format_summary(result)}")

    conn_mgr.disconnect()
    return 0 if not result.is_error else 1


def _cmd_connect(args: object, logger: Logger) -> int:
    """Connect to a database and optionally save the profile.

    Args:
        args: Parsed arguments with database, name, save.
        logger: Logger instance.

    Returns:
        Exit code.
    """
    conn_mgr = ConnectionManager()

    try:
        driver = conn_mgr.connect(getattr(args, "database", ""))
    except Exception as exc:
        print(f"Connection failed: {exc}", file=sys.stderr)
        return 1

    print(f"Connected to: {driver.database_name}")
    print(f"Driver: {driver.driver_name}")

    tables = driver.list_tables()
    print(f"Tables ({len(tables)}):")
    for table in tables:
        cols = driver.describe_table(table)
        print(f"  - {table} ({len(cols)} columns)")

    # Save profile if requested
    if getattr(args, "save", False):
        name = getattr(args, "name", None)
        if not name:
            # Auto-generate name from database path
            name = driver.database_name.split("/")[-1] or "default"

        profile = ConnectionProfile(
            name=name,
            driver=driver.driver_name,
            connection_string=getattr(args, "database", ""),
        )
        conn_mgr.add_profile(profile)
        print(f"\nProfile saved as: {name}")

    conn_mgr.disconnect()
    return 0


def _cmd_list(args: object, logger: Logger) -> int:
    """List saved connection profiles.

    Args:
        args: Parsed arguments with verbose flag.
        logger: Logger instance.

    Returns:
        Exit code.
    """
    conn_mgr = ConnectionManager()
    profiles = conn_mgr.list_profiles()

    if not profiles:
        print("No saved connections.")
        return 0

    verbose = getattr(args, "verbose", False)
    print(f"Saved Connections ({len(profiles)}):")
    print()

    for profile in profiles:
        if verbose:
            print(f"  Name:     {profile.name}")
            print(f"  Driver:   {profile.driver}")
            print(f"  String:   {profile.connection_string}")
            if profile.options:
                print(f"  Options:  {profile.options}")
            print()
        else:
            print(f"  - {profile.name} ({profile.driver}): {profile.connection_string}")

    return 0


def _cmd_export(args: object, logger: Logger) -> int:
    """Export query results to a file.

    Args:
        args: Parsed arguments with format, output, database, query.
        logger: Logger instance.

    Returns:
        Exit code.
    """
    conn_mgr = ConnectionManager()

    try:
        driver = conn_mgr.connect(getattr(args, "database", ""))
    except Exception as exc:
        print(f"Connection failed: {exc}", file=sys.stderr)
        return 1

    executor = QueryExecutor(driver=driver)
    result = executor.execute(getattr(args, "query", ""))

    if result.is_error:
        print(f"Query error: {result.error}", file=sys.stderr)
        conn_mgr.disconnect()
        return 1

    formatter = ResultFormatter()
    fmt = getattr(args, "format", "csv")
    output = formatter.format(result, fmt)

    output_path = getattr(args, "output", None)
    if output_path:
        try:
            with open(output_path, "w", encoding="utf-8") as f:
                f.write(output)
            print(f"Exported {result.rowcount} rows to {output_path}")
        except OSError as exc:
            print(f"Failed to write file: {exc}", file=sys.stderr)
            conn_mgr.disconnect()
            return 1
    else:
        print(output)

    conn_mgr.disconnect()
    return 0


def _cmd_info(args: object, logger: Logger) -> int:
    """Show database information.

    Args:
        args: Parsed arguments with database.
        logger: Logger instance.

    Returns:
        Exit code.
    """
    conn_mgr = ConnectionManager()

    try:
        driver = conn_mgr.connect(getattr(args, "database", ""))
    except Exception as exc:
        print(f"Connection failed: {exc}", file=sys.stderr)
        return 1

    print(f"Database Information")
    print(f"  Driver:   {driver.driver_name}")
    print(f"  Database: {driver.database_name}")

    tables = driver.list_tables()
    print(f"  Tables:   {len(tables)}")

    if hasattr(driver, "get_database_size"):
        size = driver.get_database_size()
        if size > 0:
            # Format size
            for unit in ("B", "KB", "MB", "GB"):
                if size < 1024:
                    print(f"  Size:     {size:.1f} {unit}")
                    break
                size /= 1024

    print()
    for table in tables:
        cols = driver.describe_table(table)
        indexes = driver.list_indexes(table)
        print(f"  Table: {table}")
        print(f"    Columns: {len(cols)}")
        for col in cols:
            col_name = col.get("name", "?")
            col_type = col.get("type", "?")
            pk = " [PK]" if col.get("pk", 0) else ""
            notnull = " NOT NULL" if col.get("notnull", 0) else ""
            print(f"      {col_name}: {col_type}{pk}{notnull}")
        if indexes:
            print(f"    Indexes: {len(indexes)}")
            for idx in indexes:
                print(f"      - {idx.get('name', '?')}")
        print()

    conn_mgr.disconnect()
    return 0


if __name__ == "__main__":
    sys.exit(main())
