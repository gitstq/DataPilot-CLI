"""
SQL query executor for DataPilot-CLI.

Handles safe SQL query execution with parameterized queries,
multi-statement support, and execution time tracking.
"""

from __future__ import annotations

import re
import time
from typing import Any, Dict, List, Optional, Tuple

from datapilot_cli.core.history import HistoryManager
from datapilot_cli.drivers.base import BaseDriver, DriverResult


class QueryExecutor:
    """Executes SQL queries against a connected database.

    Features:
    - Parameterized query support for SQL injection prevention
    - Multi-statement execution (split by semicolons)
    - Execution time tracking
    - Automatic query history logging
    - Query validation and error reporting
    """

    # Pattern to split SQL statements, respecting strings and comments
    _STATEMENT_SPLIT_PATTERN = re.compile(
        r";\s*(?=(?:[^\'\"]*(?:\'[^\']*\'|\"[^\"]*\"))*[^\'\"]*$)"
    )

    # Pattern to detect SQL comments
    _COMMENT_PATTERN = re.compile(
        r"--[^\n]*|/\*[\s\S]*?\*/"
    )

    def __init__(
        self,
        driver: Optional[BaseDriver] = None,
        history_manager: Optional[HistoryManager] = None,
    ) -> None:
        """Initialize the query executor.

        Args:
            driver: Database driver to execute queries against.
            history_manager: Optional history manager for logging queries.
        """
        self._driver = driver
        self._history_manager = history_manager

    @property
    def driver(self) -> Optional[BaseDriver]:
        """Get the current database driver."""
        return self._driver

    @driver.setter
    def driver(self, value: Optional[BaseDriver]) -> None:
        """Set the database driver."""
        self._driver = value

    def execute(
        self,
        query: str,
        params: Optional[Tuple[Any, ...]] = None,
        save_history: bool = True,
    ) -> DriverResult:
        """Execute a single SQL query.

        Args:
            query: SQL query string.
            params: Optional parameter tuple for parameterized queries.
            save_history: Whether to save the query to history.

        Returns:
            DriverResult containing the execution results.
        """
        if not self._driver:
            return DriverResult(error="No database connection")

        if not self._driver.is_connected:
            return DriverResult(error="Database connection is closed")

        cleaned = self._clean_query(query)
        if not cleaned:
            return DriverResult(error="Empty query")

        result = self._driver.execute(cleaned, params)

        if save_history and self._history_manager and not result.is_error:
            self._history_manager.add_query(
                query=cleaned,
                elapsed_time=result.elapsed_time,
                row_count=result.rowcount,
            )

        return result

    def execute_multi(
        self,
        query: str,
        save_history: bool = True,
    ) -> List[DriverResult]:
        """Execute multiple SQL statements separated by semicolons.

        Args:
            query: SQL string containing multiple statements.
            save_history: Whether to save each query to history.

        Returns:
            List of DriverResult objects, one per statement.
        """
        if not self._driver:
            return [DriverResult(error="No database connection")]

        if not self._driver.is_connected:
            return [DriverResult(error="Database connection is closed")]

        statements = self._split_statements(query)
        results: List[DriverResult] = []

        for stmt in statements:
            cleaned = self._clean_query(stmt)
            if not cleaned:
                continue
            result = self._driver.execute(cleaned)
            results.append(result)

            if save_history and self._history_manager and not result.is_error:
                self._history_manager.add_query(
                    query=cleaned,
                    elapsed_time=result.elapsed_time,
                    row_count=result.rowcount,
                )

        return results

    def execute_file(self, file_path: str) -> List[DriverResult]:
        """Execute SQL statements from a file.

        Args:
            file_path: Path to the SQL file.

        Returns:
            List of DriverResult objects.
        """
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                content = f.read()
        except OSError as exc:
            return [DriverResult(error=f"Failed to read file: {exc}")]

        return self.execute_multi(content)

    def validate_query(self, query: str) -> Tuple[bool, Optional[str]]:
        """Basic SQL query validation.

        Checks for common issues like unbalanced parentheses,
        unterminated strings, and empty statements.

        Args:
            query: SQL query string to validate.

        Returns:
            Tuple of (is_valid, error_message).
        """
        cleaned = self._clean_query(query)
        if not cleaned:
            return False, "Empty query"

        # Check for balanced parentheses
        paren_count = 0
        in_string = False
        string_char = ""
        i = 0
        while i < len(cleaned):
            ch = cleaned[i]
            if in_string:
                if ch == string_char:
                    if i + 1 < len(cleaned) and cleaned[i + 1] == string_char:
                        i += 1  # Skip escaped quote
                    else:
                        in_string = False
            else:
                if ch in ("'", '"'):
                    in_string = True
                    string_char = ch
                elif ch == "(":
                    paren_count += 1
                elif ch == ")":
                    paren_count -= 1
                    if paren_count < 0:
                        return False, "Unbalanced parentheses: unexpected ')'"
            i += 1

        if in_string:
            return False, "Unterminated string literal"
        if paren_count != 0:
            return False, "Unbalanced parentheses"

        return True, None

    @staticmethod
    def _clean_query(query: str) -> str:
        """Remove comments and trim whitespace from a query.

        Args:
            query: Raw SQL query.

        Returns:
            Cleaned query string.
        """
        # Remove single-line comments
        cleaned = QueryExecutor._COMMENT_PATTERN.sub("", query)
        return cleaned.strip()

    @staticmethod
    def _split_statements(query: str) -> List[str]:
        """Split a multi-statement SQL string into individual statements.

        Args:
            query: SQL string with multiple statements.

        Returns:
            List of individual SQL statements.
        """
        statements = QueryExecutor._STATEMENT_SPLIT_PATTERN.split(query)
        return [s.strip() for s in statements if s.strip()]
