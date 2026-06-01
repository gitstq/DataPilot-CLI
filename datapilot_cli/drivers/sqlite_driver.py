"""
SQLite driver implementation for DataPilot-CLI.

Provides full SQLite3 database support including schema introspection,
transaction management, and WAL mode support.
"""

from __future__ import annotations

import os
import sqlite3
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from datapilot_cli.drivers.base import BaseDriver, DriverResult


class SQLiteDriver(BaseDriver):
    """SQLite database driver using Python's built-in sqlite3 module.

    Supports full SQLite functionality including:
    - Schema introspection (tables, columns, indexes)
    - Transaction management (BEGIN, COMMIT, ROLLBACK)
    - WAL (Write-Ahead Logging) mode
    - Parameterized queries for SQL injection prevention

    Connection string format: sqlite:///path/to/database.db
    """

    def __init__(self) -> None:
        """Initialize the SQLite driver."""
        self._connection: Optional[sqlite3.Connection] = None
        self._database_path: str = ""
        self._in_transaction: bool = False

    def connect(self, connection_string: str, **kwargs: Any) -> None:
        """Connect to a SQLite database.

        Args:
            connection_string: Connection string in format sqlite:///path/to/db.db
                Use sqlite:///:memory: for in-memory databases.
            **kwargs: Additional options:
                - wal_mode (bool): Enable WAL journal mode (default: True)
                - timeout (float): Busy timeout in seconds (default: 30.0)
                - check_same_thread (bool): Thread safety check (default: False)

        Raises:
            ValueError: If connection string format is invalid.
            sqlite3.Error: If the connection fails.
        """
        parsed = self._parse_connection_string(connection_string)
        self._database_path = parsed

        wal_mode = kwargs.get("wal_mode", True)
        timeout = kwargs.get("timeout", 30.0)
        check_same_thread = kwargs.get("check_same_thread", False)

        try:
            # Ensure parent directory exists for file-based databases
            if parsed != ":memory:":
                db_path = Path(parsed)
                if db_path.parent and str(db_path.parent) != ".":
                    db_path.parent.mkdir(parents=True, exist_ok=True)

            self._connection = sqlite3.connect(
                parsed,
                timeout=timeout,
                check_same_thread=check_same_thread,
            )
            self._connection.row_factory = sqlite3.Row

            # Enable WAL mode for better concurrent access
            if wal_mode and parsed != ":memory:":
                self._connection.execute("PRAGMA journal_mode=WAL;")
                self._connection.execute("PRAGMA synchronous=NORMAL;")

            # Enable foreign key support
            self._connection.execute("PRAGMA foreign_keys=ON;")

        except sqlite3.Error as exc:
            self._connection = None
            raise

    def disconnect(self) -> None:
        """Close the SQLite database connection.

        Rolls back any uncommitted transaction before closing.
        """
        if self._connection:
            try:
                if self._in_transaction:
                    self._connection.rollback()
                    self._in_transaction = False
                self._connection.close()
            except sqlite3.Error:
                pass
            finally:
                self._connection = None

    def execute(
        self,
        query: str,
        params: Optional[Tuple[Any, ...]] = None,
    ) -> DriverResult:
        """Execute a SQL query against the SQLite database.

        Args:
            query: SQL query string.
            params: Optional parameter tuple for safe parameterized queries.

        Returns:
            DriverResult with columns, rows, and execution metadata.
        """
        if not self._connection:
            return DriverResult(error="Not connected to database")

        start_time = time.monotonic()
        cursor: Optional[sqlite3.Cursor] = None

        try:
            cursor = self._connection.cursor()

            # Detect if this is a SELECT-like query
            query_upper = query.strip().upper()
            is_select = query_upper.startswith(
                ("SELECT", "PRAGMA", "EXPLAIN", "WITH")
            )

            if params:
                cursor.execute(query, params)
            else:
                cursor.execute(query)

            result = DriverResult(
                elapsed_time=time.monotonic() - start_time,
            )

            if is_select and cursor.description:
                result.columns = [
                    col[0] for col in cursor.description
                ]
                result.rows = [list(row) for row in cursor.fetchall()]
                result.rowcount = len(result.rows)
            else:
                result.rowcount = cursor.rowcount
                result.lastrowid = cursor.lastrowid

            # Auto-commit for DDL/DML outside explicit transactions
            if not self._in_transaction:
                self._connection.commit()

            return result

        except sqlite3.Error as exc:
            if self._connection and not self._in_transaction:
                self._connection.rollback()
            return DriverResult(
                error=f"{type(exc).__name__}: {exc}",
                elapsed_time=time.monotonic() - start_time,
            )
        finally:
            if cursor:
                cursor.close()

    def execute_many(
        self,
        query: str,
        params_list: List[Tuple[Any, ...]],
    ) -> DriverResult:
        """Execute a SQL query with multiple parameter sets.

        Args:
            query: SQL query string (typically INSERT or UPDATE).
            params_list: List of parameter tuples.

        Returns:
            DriverResult with total rowcount and execution metadata.
        """
        if not self._connection:
            return DriverResult(error="Not connected to database")

        start_time = time.monotonic()
        cursor: Optional[sqlite3.Cursor] = None

        try:
            cursor = self._connection.cursor()
            cursor.executemany(query, params_list)

            result = DriverResult(
                rowcount=cursor.rowcount,
                lastrowid=cursor.lastrowid,
                elapsed_time=time.monotonic() - start_time,
            )

            if not self._in_transaction:
                self._connection.commit()

            return result

        except sqlite3.Error as exc:
            if self._connection and not self._in_transaction:
                self._connection.rollback()
            return DriverResult(
                error=f"{type(exc).__name__}: {exc}",
                elapsed_time=time.monotonic() - start_time,
            )
        finally:
            if cursor:
                cursor.close()

    def list_tables(self) -> List[str]:
        """List all user tables in the SQLite database.

        Returns:
            List of table names, excluding internal SQLite tables.
        """
        result = self.execute(
            "SELECT name FROM sqlite_master "
            "WHERE type='table' AND name NOT LIKE 'sqlite_%' "
            "ORDER BY name"
        )
        if result.is_error:
            return []
        return [row[0] for row in result.rows]

    def describe_table(self, table_name: str) -> List[Dict[str, Any]]:
        """Get column information for a SQLite table.

        Args:
            table_name: Name of the table to describe.

        Returns:
            List of dicts with keys: cid, name, type, notnull, default, pk.
        """
        result = self.execute(f"PRAGMA table_info([{table_name}])")
        if result.is_error:
            return []
        return result.as_dicts

    def list_indexes(self, table_name: str) -> List[Dict[str, Any]]:
        """List all indexes for a SQLite table.

        Args:
            table_name: Name of the table.

        Returns:
            List of dicts with index information.
        """
        result = self.execute(f"PRAGMA index_list([{table_name}])")
        if result.is_error:
            return []
        return result.as_dicts

    @property
    def is_connected(self) -> bool:
        """Check if connected to a SQLite database."""
        return self._connection is not None

    @property
    def database_name(self) -> str:
        """Get the database path or ':memory:'."""
        return self._database_path or "not connected"

    @property
    def driver_name(self) -> str:
        """Get the driver name."""
        return "sqlite"

    def begin_transaction(self) -> None:
        """Begin an explicit transaction."""
        if self._connection and not self._in_transaction:
            self._connection.execute("BEGIN")
            self._in_transaction = True

    def commit(self) -> None:
        """Commit the current transaction."""
        if self._connection and self._in_transaction:
            self._connection.commit()
            self._in_transaction = False

    def rollback(self) -> None:
        """Rollback the current transaction."""
        if self._connection and self._in_transaction:
            self._connection.rollback()
            self._in_transaction = False

    def get_table_schema(self, table_name: str) -> str:
        """Get the CREATE TABLE statement for a table.

        Args:
            table_name: Name of the table.

        Returns:
            The CREATE TABLE SQL statement.
        """
        result = self.execute(
            "SELECT sql FROM sqlite_master WHERE type='table' AND name=?",
            (table_name,),
        )
        if result.is_error or not result.rows:
            return ""
        return str(result.rows[0][0]) if result.rows[0][0] else ""

    def get_database_size(self) -> int:
        """Get the size of the database file in bytes.

        Returns:
            File size in bytes, or 0 for in-memory databases.
        """
        if self._database_path == ":memory:":
            return 0
        try:
            return os.path.getsize(self._database_path)
        except OSError:
            return 0

    @staticmethod
    def _parse_connection_string(connection_string: str) -> str:
        """Parse a SQLite connection string.

        Args:
            connection_string: String in format sqlite:///path/to/db.db
                or sqlite:///:memory: for in-memory databases.

        Returns:
            Parsed database path or ':memory:'.

        Raises:
            ValueError: If the connection string format is invalid.
        """
        if connection_string == ":memory:":
            return ":memory:"

        if connection_string.startswith("sqlite:///"):
            path = connection_string[len("sqlite:///"):]
            if path == ":memory:":
                return ":memory:"
            return os.path.expanduser(path)

        if connection_string.startswith("sqlite://"):
            path = connection_string[len("sqlite://"):]
            if path == ":memory:":
                return ":memory:"
            return os.path.expanduser(path)

        # Treat as a plain file path
        return os.path.expanduser(connection_string)
