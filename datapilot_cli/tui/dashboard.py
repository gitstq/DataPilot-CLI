"""
TUI Dashboard for DataPilot-CLI.

Interactive terminal dashboard with keyboard navigation.
Uses curses on Unix systems and falls back to a basic print-based
interface on Windows or when curses is unavailable.
"""

from __future__ import annotations

import os
import platform
import sys
from typing import Any, Dict, List, Optional

from datapilot_cli.core.completer import SQLCompleter
from datapilot_cli.core.connection import ConnectionManager
from datapilot_cli.core.executor import QueryExecutor
from datapilot_cli.core.formatter import ResultFormatter
from datapilot_cli.core.history import HistoryManager
from datapilot_cli.drivers.base import BaseDriver, DriverResult
from datapilot_cli.tui.editor import SQLEditor, _Colors
from datapilot_cli.tui.viewer import ResultViewer


class Dashboard:
    """Interactive TUI dashboard for DataPilot-CLI.

    Provides:
    - Database connection status display
    - Table browser
    - SQL query editor
    - Result viewer
    - Status bar with execution info

    On Unix systems, attempts to use curses for full TUI experience.
    Falls back to a simple interactive mode on Windows or when
    curses is not available.
    """

    def __init__(
        self,
        connection_manager: Optional[ConnectionManager] = None,
        history_manager: Optional[HistoryManager] = None,
    ) -> None:
        """Initialize the dashboard.

        Args:
            connection_manager: Connection manager instance.
            history_manager: History manager instance.
        """
        self._conn_mgr = connection_manager or ConnectionManager()
        self._history_mgr = history_manager or HistoryManager()
        self._executor = QueryExecutor(
            driver=self._conn_mgr.active_connection,
            history_manager=self._history_mgr,
        )
        self._formatter = ResultFormatter()
        self._editor = SQLEditor()
        self._viewer = ResultViewer()
        self._completer = SQLCompleter()
        self._running = True
        self._last_result: Optional[DriverResult] = None
        self._last_time: float = 0.0

    def run(self) -> None:
        """Run the interactive dashboard.

        Attempts curses mode on Unix, falls back to basic mode.
        """
        if self._try_curses():
            return

        # Fallback to basic interactive mode
        self._run_basic_mode()

    def _try_curses(self) -> bool:
        """Try to run the dashboard in curses mode.

        Returns:
            True if curses mode was used, False otherwise.
        """
        if platform.system() == "Windows":
            return False

        try:
            import curses
        except ImportError:
            return False

        try:
            curses.wrapper(self._curses_main)
            return True
        except Exception:
            return False

    def _curses_main(self, stdscr: Any) -> None:
        """Curses-based dashboard main loop.

        Args:
            stdscr: Curses standard screen object.
        """
        import curses

        # Initialize curses settings
        curses.curs_set(1)
        stdscr.nodelay(True)
        stdscr.timeout(100)

        # Colors
        curses.start_color()
        curses.init_pair(1, curses.COLOR_CYAN, curses.COLOR_BLACK)
        curses.init_pair(2, curses.COLOR_GREEN, curses.COLOR_BLACK)
        curses.init_pair(3, curses.COLOR_YELLOW, curses.COLOR_BLACK)
        curses.init_pair(4, curses.COLOR_RED, curses.COLOR_BLACK)
        curses.init_pair(5, curses.COLOR_WHITE, curses.COLOR_BLUE)
        curses.init_pair(6, curses.COLOR_BLACK, curses.COLOR_WHITE)

        height, width = stdscr.getmaxyx()

        while self._running:
            stdscr.clear()

            # Draw header
            header = " DataPilot-CLI "
            if self._conn_mgr.is_connected:
                header += f"| DB: {self._conn_mgr.active_connection.database_name} "
            stdscr.addstr(0, 0, header, curses.color_pair(5))
            stdscr.addstr(0, width - 1, " ")

            # Draw table list panel
            self._draw_table_panel(stdscr, 1, 0, height // 3, width // 3)

            # Draw editor panel
            self._draw_editor_panel(
                stdscr, 1, width // 3, height // 3, 2 * width // 3
            )

            # Draw result panel
            self._draw_result_panel(
                stdscr, height // 3 + 1, 0, height - height // 3 - 2, width
            )

            # Draw status bar
            status = "Ctrl+Q:Quit | Ctrl+E:Editor | F5:Execute | Tab:Panels"
            if self._last_time > 0:
                status += f" | Last: {self._last_time:.3f}s"
            stdscr.addstr(
                height - 1, 0, status[:width - 1], curses.color_pair(5)
            )

            stdscr.refresh()

            # Handle input
            try:
                key = stdscr.getch()
                self._handle_curses_key(key, stdscr)
            except Exception:
                pass

    def _draw_table_panel(
        self, stdscr: Any, y: int, x: int, h: int, w: int
    ) -> None:
        """Draw the table list panel.

        Args:
            stdscr: Curses screen.
            y, x: Panel position.
            h, w: Panel dimensions.
        """
        import curses

        stdscr.addstr(y, x, " Tables ", curses.color_pair(5))
        tables = []
        if self._conn_mgr.is_connected and self._conn_mgr.active_connection:
            tables = self._conn_mgr.active_connection.list_tables()

        for i, table in enumerate(tables[:h - 2]):
            if y + 1 + i < y + h:
                stdscr.addstr(y + 1 + i, x + 1, f"  {table}")

        if not tables:
            stdscr.addstr(y + 1, x + 1, "  (no tables)")

    def _draw_editor_panel(
        self, stdscr: Any, y: int, x: int, h: int, w: int
    ) -> None:
        """Draw the SQL editor panel.

        Args:
            stdscr: Curses screen.
            y, x: Panel position.
            h, w: Panel dimensions.
        """
        import curses

        stdscr.addstr(y, x, " SQL Editor ", curses.color_pair(5))
        lines = self._editor.buffer
        if not lines:
            stdscr.addstr(y + 1, x + 1, "  Enter SQL query...")
            return

        for i, line in enumerate(lines[:h - 2]):
            if y + 1 + i < y + h:
                display = line[:w - 4]
                stdscr.addstr(y + 1 + i, x + 1, f"  {display}")

    def _draw_result_panel(
        self, stdscr: Any, y: int, x: int, h: int, w: int
    ) -> None:
        """Draw the result viewer panel.

        Args:
            stdscr: Curses screen.
            y, x: Panel position.
            h, w: Panel dimensions.
        """
        import curses

        stdscr.addstr(y, x, " Results ", curses.color_pair(5))

        if not self._last_result:
            stdscr.addstr(y + 1, x + 1, "  Execute a query to see results")
            return

        if self._last_result.is_error:
            error_msg = self._last_result.error or "Unknown error"
            stdscr.addstr(
                y + 1, x + 1, f"  Error: {error_msg[:w - 6]}",
                curses.color_pair(4),
            )
            return

        # Show formatted results
        try:
            output = self._formatter.format_table(
                self._last_result, max_rows=h - 3
            )
        except Exception:
            output = f"  {self._last_result.rowcount} rows"

        for i, line in enumerate(output.split("\n")[:h - 2]):
            if y + 1 + i < y + h:
                display = line[:w - 2]
                stdscr.addstr(y + 1 + i, x + 1, display)

    def _handle_curses_key(self, key: int, stdscr: Any) -> None:
        """Handle keyboard input in curses mode.

        Args:
            key: Key code.
            stdscr: Curses screen.
        """
        import curses

        if key == curses.KEY_F5:
            self._execute_current_query()
        elif key == 17:  # Ctrl+Q
            self._running = False
        elif key == 5:  # Ctrl+E
            self._enter_editor_mode(stdscr)
        elif key == 9:  # Tab
            pass  # Panel switching placeholder
        elif key == curses.KEY_RESIZE:
            pass  # Handle resize

    def _enter_editor_mode(self, stdscr: Any) -> None:
        """Enter inline SQL editor mode.

        Args:
            stdscr: Curses screen.
        """
        import curses

        height, width = stdscr.getmaxyx()
        editor_y = height // 3 + 1

        stdscr.addstr(editor_y, 0, " Enter SQL (Enter to execute, Esc to cancel): ")
        curses.echo()
        query = ""
        try:
            query = stdscr.getstr(
                editor_y, 0, width - 1
            ).decode("utf-8", errors="replace").strip()
        except Exception:
            pass
        curses.noecho()

        if query:
            self._editor.set_text(query)
            self._execute_current_query()

    def _execute_current_query(self) -> None:
        """Execute the current query in the editor."""
        query = self._editor.text.strip()
        if not query:
            return

        # Update executor driver
        self._executor.driver = self._conn_mgr.active_connection

        result = self._executor.execute(query)
        self._last_result = result
        self._last_time = result.elapsed_time

    def _run_basic_mode(self) -> None:
        """Run the dashboard in basic interactive mode.

        Provides a simple REPL interface for systems without curses.
        """
        self._print_banner()

        while self._running:
            try:
                query = self._editor.read_multiline_input()
            except (EOFError, KeyboardInterrupt):
                print()
                break

            if not query or query.strip() == "":
                continue

            # Handle special commands
            stripped = query.strip().lower()
            if stripped in (".quit", ".exit", "exit", "quit"):
                break
            elif stripped == ".help":
                self._print_help()
                continue
            elif stripped == ".tables":
                self._list_tables()
                continue
            elif stripped == ".info":
                self._show_info()
                continue
            elif stripped == ".history":
                self._show_history()
                continue
            elif stripped == ".clear":
                self._editor.clear()
                print("Buffer cleared.")
                continue
            elif stripped.startswith(".format "):
                fmt = stripped.split(None, 1)[1].strip()
                self._viewer.set_format(fmt)
                print(f"Output format set to: {fmt}")
                continue
            elif stripped.startswith(".export "):
                self._handle_export(stripped)
                continue
            elif stripped.startswith(".connect "):
                self._handle_connect(stripped)
                continue
            elif stripped.startswith(".stats"):
                if self._last_result:
                    print(self._viewer.display_stats())
                else:
                    print("No results to analyze.")
                continue

            # Execute SQL query
            self._execute_and_display(query)

        print("\nGoodbye!")

    def _execute_and_display(self, query: str) -> None:
        """Execute a query and display results.

        Args:
            query: SQL query string.
        """
        self._editor.set_text(query)

        # Update executor driver
        self._executor.driver = self._conn_mgr.active_connection

        result = self._executor.execute(query)
        self._last_result = result
        self._last_time = result.elapsed_time

        if result.is_error:
            print(f"\n{_Colors.BRIGHT_RED}Error:{_Colors.RESET} {result.error}")
            return

        # Display results
        output = self._viewer.set_result(result)
        print()
        print(self._viewer.display())
        print()
        print(f"  {self._formatter.format_summary(result)}")

    def _handle_export(self, command: str) -> None:
        """Handle the .export command.

        Args:
            command: Export command string.
        """
        if not self._last_result:
            print("No results to export. Execute a query first.")
            return

        parts = command.split(None, 2)
        if len(parts) < 2:
            print("Usage: .export <format> [output_file]")
            return

        fmt = parts[1].lower()
        if fmt not in ("csv", "json", "table"):
            print(f"Unsupported format: {fmt}. Use csv, json, or table.")
            return

        output = self._formatter.format(self._last_result, fmt)

        if len(parts) >= 3:
            filepath = parts[2]
            try:
                with open(filepath, "w", encoding="utf-8") as f:
                    f.write(output)
                print(f"Exported to {filepath}")
            except OSError as exc:
                print(f"Failed to write file: {exc}")
        else:
            print(output)

    def _handle_connect(self, command: str) -> None:
        """Handle the .connect command.

        Args:
            command: Connect command string.
        """
        parts = command.split(None, 2)
        if len(parts) < 2:
            print("Usage: .connect <connection_string> [profile_name]")
            return

        conn_str = parts[1]
        profile_name = parts[2] if len(parts) >= 3 else None

        try:
            self._conn_mgr.connect(
                connection_string=conn_str,
                profile_name=profile_name,
            )
            self._executor.driver = self._conn_mgr.active_connection

            # Update completer schema
            if self._conn_mgr.active_connection:
                tables = self._conn_mgr.active_connection.list_tables()
                columns: Dict[str, List[str]] = {}
                for table in tables:
                    desc = self._conn_mgr.active_connection.describe_table(table)
                    columns[table] = [c.get("name", "") for c in desc]
                self._completer.set_schema(tables, columns)

            db_name = self._conn_mgr.active_connection.database_name
            print(f"Connected to: {db_name}")
        except Exception as exc:
            print(f"Connection failed: {exc}")

    def _list_tables(self) -> None:
        """List all tables in the connected database."""
        if not self._conn_mgr.is_connected:
            print("Not connected to a database.")
            return

        tables = self._conn_mgr.active_connection.list_tables()
        if not tables:
            print("No tables found.")
            return

        print(f"\nTables ({len(tables)}):")
        for table in tables:
            print(f"  - {table}")
        print()

    def _show_info(self) -> None:
        """Show database connection information."""
        if not self._conn_mgr.is_connected:
            print("Not connected to a database.")
            return

        driver = self._conn_mgr.active_connection
        print(f"\nDatabase Information:")
        print(f"  Driver: {driver.driver_name}")
        print(f"  Database: {driver.database_name}")
        tables = driver.list_tables()
        print(f"  Tables: {len(tables)}")
        for table in tables:
            cols = driver.describe_table(table)
            print(f"    {table}: {len(cols)} columns")
        print()

    def _show_history(self) -> None:
        """Show recent query history."""
        entries = self._history_mgr.get_recent(10)
        if not entries:
            print("No query history.")
            return

        print(f"\nRecent Queries ({len(entries)}):")
        for i, entry in enumerate(entries, 1):
            query_preview = entry.query[:60]
            if len(entry.query) > 60:
                query_preview += "..."
            print(f"  {i}. [{entry.time_str}] {query_preview}")
            print(f"     Rows: {entry.row_count}, Time: {entry.elapsed_time:.3f}s")
        print()

    @staticmethod
    def _print_banner() -> None:
        """Print the welcome banner."""
        banner = f"""
{_Colors.BRIGHT_CYAN}{_Colors.BOLD}  ____                 _       __     __
 |  _ \\ _ __ ___  ___(_)_ __ / _|   / _|
 | |_) | '__/ _ \\/ __| | '_ \\ |_  | |_
 |  __/| | | (_) \\__ \\ | | | |  _| |  _|
 |_|   |_|  \\___/|___/_|_| |_|_|  |_|{_Colors.RESET}

{_Colors.BRIGHT_WHITE}  DataPilot-CLI v1.0.0{_Colors.RESET}
{_Colors.DIM}  Lightweight Terminal Multi-Database Management Engine{_Colors.RESET}

{_Colors.DIM}  Type .help for available commands{_Colors.RESET}
"""
        print(banner)

    @staticmethod
    def _print_help() -> None:
        """Print help information."""
        help_text = f"""
{_Colors.BOLD}Available Commands:{_Colors.RESET}

{_Colors.BRIGHT_CYAN}  SQL Queries:{_Colors.RESET}
    SELECT * FROM table;       Execute SQL query
    INSERT INTO ...;           End with semicolon

{_Colors.BRIGHT_CYAN}  Dot Commands:{_Colors.RESET}
    .help                      Show this help
    .tables                    List all tables
    .info                      Show database info
    .connect <conn_str>        Connect to database
    .export <fmt> [file]       Export results (csv/json/table)
    .format <fmt>              Set output format
    .stats                     Show column statistics
    .history                   Show query history
    .clear                     Clear editor buffer
    .quit / .exit              Exit DataPilot

{_Colors.BRIGHT_CYAN}  Connection Strings:{_Colors.RESET}
    sqlite:///path/to/db.db    SQLite database
    :memory:                   In-memory database

{_Colors.BRIGHT_CYAN}  Keyboard Shortcuts (curses mode):{_Colors.RESET}
    Ctrl+Q                     Quit
    Ctrl+E                     Enter editor
    F5                         Execute query
    Tab                        Switch panels
"""
        print(help_text)
