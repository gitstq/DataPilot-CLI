"""
Result formatter for DataPilot-CLI.

Formats query results in table, JSON, and CSV formats.
Uses only Python standard library modules.
"""

from __future__ import annotations

import csv
import io
import json
import os
import shutil
from typing import Any, Dict, List, Optional

from datapilot_cli.drivers.base import DriverResult


class ResultFormatter:
    """Formats database query results into various output formats.

    Supported formats:
    - table: Aligned ASCII table with borders
    - json: JSON array of objects
    - csv: Comma-separated values

    The table formatter auto-detects terminal width and truncates
    columns that exceed available space.
    """

    DEFAULT_MIN_WIDTH = 3
    DEFAULT_MAX_COL_WIDTH = 50
    DEFAULT_PADDING = 2

    def __init__(self, max_col_width: Optional[int] = None) -> None:
        """Initialize the result formatter.

        Args:
            max_col_width: Maximum width for a single column.
                Defaults to DEFAULT_MAX_COL_WIDTH.
        """
        self._max_col_width = max_col_width or self.DEFAULT_MAX_COL_WIDTH

    def format(
        self,
        result: DriverResult,
        fmt: str = "table",
    ) -> str:
        """Format a query result in the specified format.

        Args:
            result: DriverResult to format.
            fmt: Output format - 'table', 'json', or 'csv'.

        Returns:
            Formatted string representation.

        Raises:
            ValueError: If the format is not supported.
        """
        if result.is_error:
            return f"Error: {result.error}"

        formatters = {
            "table": self.format_table,
            "json": self.format_json,
            "csv": self.format_csv,
        }

        formatter = formatters.get(fmt.lower())
        if not formatter:
            raise ValueError(
                f"Unsupported format: {fmt}. "
                f"Supported formats: {list(formatters.keys())}"
            )

        return formatter(result)

    def format_table(
        self,
        result: DriverResult,
        max_rows: Optional[int] = None,
    ) -> str:
        """Format results as an aligned ASCII table.

        Args:
            result: DriverResult to format.
            max_rows: Maximum number of rows to display. None for all.

        Returns:
            ASCII table string.
        """
        if not result.columns:
            return "(no results)"

        rows = result.rows[:max_rows] if max_rows else result.rows

        # Calculate column widths
        col_widths = self._calculate_column_widths(
            result.columns, rows
        )

        # Build separator line
        separator = self._build_separator(col_widths)

        # Build header
        header = self._build_row(result.columns, col_widths)

        # Build data rows
        data_rows = []
        for row in rows:
            str_row = [self._format_cell(value) for value in row]
            data_rows.append(self._build_row(str_row, col_widths))

        # Combine
        lines = [separator, header, separator]
        lines.extend(data_rows)
        lines.append(separator)

        # Add row count footer
        total = len(result.rows)
        shown = len(rows)
        if total != shown:
            lines.append(f"({shown} of {total} rows shown)")
        else:
            lines.append(f"({total} rows)")

        return "\n".join(lines)

    def format_json(self, result: DriverResult) -> str:
        """Format results as a JSON array of objects.

        Args:
            result: DriverResult to format.

        Returns:
            JSON string.
        """
        rows_as_dicts = result.as_dicts
        return json.dumps(
            rows_as_dicts,
            indent=2,
            ensure_ascii=False,
            default=self._json_default,
        )

    def format_csv(self, result: DriverResult) -> str:
        """Format results as CSV.

        Args:
            result: DriverResult to format.

        Returns:
            CSV string.
        """
        output = io.StringIO()
        writer = csv.writer(output, lineterminator="\n")

        if result.columns:
            writer.writerow(result.columns)

        for row in result.rows:
            writer.writerow([self._format_cell(v) for v in row])

        return output.getvalue()

    def format_summary(self, result: DriverResult) -> str:
        """Format a brief summary of the query result.

        Args:
            result: DriverResult to summarize.

        Returns:
            Summary string with row count and execution time.
        """
        parts = []
        if result.is_error:
            parts.append(f"ERROR: {result.error}")
        else:
            parts.append(f"Rows: {result.rowcount}")
            if result.columns:
                parts.append(f"Columns: {len(result.columns)}")
            if result.lastrowid is not None:
                parts.append(f"Last Row ID: {result.lastrowid}")
        parts.append(f"Time: {result.elapsed_time:.4f}s")
        return " | ".join(parts)

    def _calculate_column_widths(
        self,
        columns: List[str],
        rows: List[List[Any]],
    ) -> List[int]:
        """Calculate optimal column widths based on content.

        Args:
            columns: Column names.
            rows: Data rows.

        Returns:
            List of column widths.
        """
        # Get terminal width
        term_width = self._get_terminal_width()

        widths = []
        for i, col_name in enumerate(columns):
            # Start with header width
            max_w = len(str(col_name))

            # Check all row values
            for row in rows:
                if i < len(row):
                    cell_len = len(self._format_cell(row[i]))
                    max_w = max(max_w, cell_len)

            # Apply limits
            max_w = max(max_w, self.DEFAULT_MIN_WIDTH)
            max_w = min(max_w, self._max_col_width)
            widths.append(max_w)

        # If total width exceeds terminal, try to shrink columns
        total = sum(widths) + (len(widths) + 1) * 3 + len(widths) * self.DEFAULT_PADDING
        if total > term_width and term_width > 0:
            available = term_width - (len(widths) + 1) * 3
            if available > len(widths) * self.DEFAULT_MIN_WIDTH:
                per_col = available // len(widths)
                widths = [
                    max(self.DEFAULT_MIN_WIDTH, min(w, per_col))
                    for w in widths
                ]

        return widths

    @staticmethod
    def _build_separator(col_widths: List[int]) -> str:
        """Build a table separator line.

        Args:
            col_widths: Column widths.

        Returns:
            Separator string like +---+---+.
        """
        parts = ["-" * (w + 2) for w in col_widths]
        return "+" + "+".join(parts) + "+"

    @staticmethod
    def _build_row(values: List[str], col_widths: List[int]) -> str:
        """Build a table row with aligned columns.

        Args:
            values: Cell values as strings.
            col_widths: Column widths.

        Returns:
            Row string like | val1 | val2 |.
        """
        cells = []
        for val, width in zip(values, col_widths):
            truncated = val[:width] if len(val) > width else val
            cells.append(f" {truncated:<{width}} ")
        return "|" + "|".join(cells) + "|"

    @staticmethod
    def _format_cell(value: Any) -> str:
        """Format a cell value as a string.

        Args:
            value: Cell value.

        Returns:
            String representation.
        """
        if value is None:
            return "NULL"
        return str(value)

    @staticmethod
    def _get_terminal_width() -> int:
        """Get the terminal width.

        Returns:
            Terminal width in columns, or 80 if undetectable.
        """
        try:
            return shutil.get_terminal_size().columns
        except (AttributeError, OSError):
            return 80

    @staticmethod
    def _json_default(obj: Any) -> Any:
        """Default JSON serializer for non-standard types.

        Args:
            obj: Object to serialize.

        Returns:
            String representation.
        """
        if isinstance(obj, (bytes, bytearray)):
            return obj.decode("utf-8", errors="replace")
        return str(obj)
