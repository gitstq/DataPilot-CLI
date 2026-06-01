"""
Result viewer component for DataPilot-CLI TUI.

Displays query results with pagination, scrolling, and format switching.
"""

from __future__ import annotations

import sys
from typing import Any, Dict, List, Optional

from datapilot_cli.core.formatter import ResultFormatter
from datapilot_cli.drivers.base import DriverResult


class ResultViewer:
    """Query result viewer with pagination and format support.

    Features:
    - Paginated display of large result sets
    - Multiple output formats (table, JSON, CSV)
    - Column summary statistics
    - Navigation controls

    Note: This is a basic implementation for non-curses mode.
    """

    DEFAULT_PAGE_SIZE = 20

    def __init__(self, page_size: int = DEFAULT_PAGE_SIZE) -> None:
        """Initialize the result viewer.

        Args:
            page_size: Number of rows per page.
        """
        self._result: Optional[DriverResult] = None
        self._page_size = page_size
        self._current_page: int = 0
        self._format: str = "table"
        self._formatter = ResultFormatter()

    @property
    def result(self) -> Optional[DriverResult]:
        """Get the current result set."""
        return self._result

    @property
    def current_page(self) -> int:
        """Get the current page number."""
        return self._current_page

    @property
    def total_pages(self) -> int:
        """Get the total number of pages."""
        if not self._result or not self._result.rows:
            return 0
        return max(1, (len(self._result.rows) + self._page_size - 1) // self._page_size)

    @property
    def format(self) -> str:
        """Get the current output format."""
        return self._format

    def set_result(self, result: DriverResult) -> None:
        """Set a new result set to view.

        Args:
            result: Query result to display.
        """
        self._result = result
        self._current_page = 0

    def set_format(self, fmt: str) -> None:
        """Set the output format.

        Args:
            fmt: Format string ('table', 'json', 'csv').
        """
        self._format = fmt

    def display(self, page: Optional[int] = None) -> str:
        """Display the current result set.

        Args:
            page: Optional page number to display. None for current page.

        Returns:
            Formatted output string.
        """
        if not self._result:
            return "(no results)"

        if page is not None:
            self._current_page = max(0, min(page, self.total_pages - 1))

        if self._result.is_error:
            return f"Error: {self._result.error}"

        if self._format == "json":
            return self._formatter.format_json(self._result)

        if self._format == "csv":
            return self._formatter.format_csv(self._result)

        # Table format with pagination
        start = self._current_page * self._page_size
        end = start + self._page_size

        paginated_result = DriverResult(
            columns=self._result.columns,
            rows=self._result.rows[start:end],
            rowcount=len(self._result.rows[start:end]),
            elapsed_time=self._result.elapsed_time,
        )

        output = self._formatter.format_table(paginated_result)

        # Add pagination info
        if self.total_pages > 1:
            output += f"\nPage {self._current_page + 1}/{self.total_pages}"
            output += " (n=next, p=prev, f=first, l=last, j=json, c=csv)"

        return output

    def next_page(self) -> Optional[str]:
        """Go to the next page.

        Returns:
            Display string if page changed, None otherwise.
        """
        if self._current_page < self.total_pages - 1:
            self._current_page += 1
            return self.display()
        return None

    def prev_page(self) -> Optional[str]:
        """Go to the previous page.

        Returns:
            Display string if page changed, None otherwise.
        """
        if self._current_page > 0:
            self._current_page -= 1
            return self.display()
        return None

    def first_page(self) -> str:
        """Go to the first page.

        Returns:
            Display string.
        """
        self._current_page = 0
        return self.display()

    def last_page(self) -> str:
        """Go to the last page.

        Returns:
            Display string.
        """
        if self.total_pages > 0:
            self._current_page = self.total_pages - 1
        return self.display()

    def get_column_stats(self) -> List[Dict[str, Any]]:
        """Calculate basic statistics for each column.

        Returns:
            List of dicts with column statistics.
        """
        if not self._result or not self._result.columns or not self._result.rows:
            return []

        stats: List[Dict[str, Any]] = []
        num_cols = len(self._result.columns)

        for col_idx in range(num_cols):
            col_name = self._result.columns[col_idx]
            values = [
                row[col_idx]
                for row in self._result.rows
                if col_idx < len(row)
            ]

            non_null = [v for v in values if v is not None]
            stat: Dict[str, Any] = {
                "column": col_name,
                "total": len(values),
                "nulls": len(values) - len(non_null),
                "unique": len(set(str(v) for v in non_null)),
            }

            # Try numeric stats
            numeric_values = []
            for v in non_null:
                try:
                    numeric_values.append(float(v))
                except (ValueError, TypeError):
                    pass

            if numeric_values and len(numeric_values) == len(non_null):
                stat["min"] = min(numeric_values)
                stat["max"] = max(numeric_values)
                stat["avg"] = sum(numeric_values) / len(numeric_values)
                stat["type"] = "numeric"
            else:
                stat["type"] = "text"

            stats.append(stat)

        return stats

    def display_stats(self) -> str:
        """Display column statistics.

        Returns:
            Formatted statistics string.
        """
        stats = self.get_column_stats()
        if not stats:
            return "(no statistics available)"

        lines = ["Column Statistics:", ""]

        for stat in stats:
            line = f"  {stat['column']}: "
            line += f"{stat['total']} rows"
            if stat["nulls"] > 0:
                line += f", {stat['nulls']} nulls"
            line += f", {stat['unique']} unique"
            if stat["type"] == "numeric":
                line += f", min={stat['min']}, max={stat['max']}, avg={stat['avg']:.2f}"
            lines.append(line)

        return "\n".join(lines)
