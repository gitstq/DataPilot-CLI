"""Unit tests for the result formatter."""

import json
import unittest

from datapilot_cli.core.formatter import ResultFormatter
from datapilot_cli.drivers.base import DriverResult


class TestResultFormatter(unittest.TestCase):
    """Tests for the ResultFormatter class."""

    def setUp(self) -> None:
        """Set up test fixtures."""
        self.formatter = ResultFormatter()
        self.sample_result = DriverResult(
            columns=["id", "name", "age"],
            rows=[
                [1, "Alice", 30],
                [2, "Bob", 25],
                [3, "Charlie", 35],
            ],
            rowcount=3,
            elapsed_time=0.001,
        )

    def test_format_table(self) -> None:
        """Test formatting results as a table."""
        output = self.formatter.format_table(self.sample_result)
        self.assertIn("+", output)
        self.assertIn("id", output)
        self.assertIn("name", output)
        self.assertIn("Alice", output)
        self.assertIn("Bob", output)
        self.assertIn("Charlie", output)
        self.assertIn("3 rows", output)

    def test_format_table_empty_result(self) -> None:
        """Test formatting empty results."""
        result = DriverResult(columns=["id", "name"], rows=[], rowcount=0)
        output = self.formatter.format_table(result)
        self.assertIn("id", output)
        self.assertIn("name", output)
        self.assertIn("0 rows", output)

    def test_format_table_no_columns(self) -> None:
        """Test formatting a result with no columns."""
        result = DriverResult(columns=[], rows=[], rowcount=0)
        output = self.formatter.format_table(result)
        self.assertEqual(output, "(no results)")

    def test_format_table_max_rows(self) -> None:
        """Test table formatting with row limit."""
        output = self.formatter.format_table(self.sample_result, max_rows=2)
        self.assertIn("2 of 3 rows", output)

    def test_format_table_null_values(self) -> None:
        """Test table formatting with NULL values."""
        result = DriverResult(
            columns=["id", "name"],
            rows=[[1, None], [2, "Test"]],
            rowcount=2,
        )
        output = self.formatter.format_table(result)
        self.assertIn("NULL", output)

    def test_format_table_alignment(self) -> None:
        """Test that table columns are properly aligned."""
        result = DriverResult(
            columns=["short", "very_long_column_name"],
            rows=[
                ["a", "short_val"],
                ["b", "much_longer_value_here"],
            ],
            rowcount=2,
        )
        output = self.formatter.format_table(result)
        lines = output.split("\n")
        # Check that separator lines have consistent width
        separator_widths = set()
        for line in lines:
            if line.startswith("+") and line.endswith("+"):
                separator_widths.add(len(line))
        self.assertEqual(len(separator_widths), 1, "All separators should have same width")

    def test_format_json(self) -> None:
        """Test formatting results as JSON."""
        output = self.formatter.format_json(self.sample_result)
        data = json.loads(output)
        self.assertIsInstance(data, list)
        self.assertEqual(len(data), 3)
        self.assertEqual(data[0]["name"], "Alice")
        self.assertEqual(data[1]["age"], 25)

    def test_format_json_empty(self) -> None:
        """Test formatting empty results as JSON."""
        result = DriverResult(columns=["id"], rows=[], rowcount=0)
        output = self.formatter.format_json(result)
        data = json.loads(output)
        self.assertEqual(data, [])

    def test_format_csv(self) -> None:
        """Test formatting results as CSV."""
        output = self.formatter.format_csv(self.sample_result)
        lines = output.strip().split("\n")
        self.assertEqual(len(lines), 4)  # header + 3 rows
        self.assertEqual(lines[0], "id,name,age")
        self.assertIn("Alice", lines[1])

    def test_format_csv_empty(self) -> None:
        """Test formatting empty results as CSV."""
        result = DriverResult(columns=["id"], rows=[], rowcount=0)
        output = self.formatter.format_csv(result)
        lines = output.strip().split("\n")
        self.assertEqual(len(lines), 1)
        self.assertEqual(lines[0], "id")

    def test_format_csv_with_special_chars(self) -> None:
        """Test CSV formatting with special characters."""
        result = DriverResult(
            columns=["name"],
            rows=[["Alice, Bob"], ["Charlie \"Chuck\""]],
            rowcount=2,
        )
        output = self.formatter.format_csv(result)
        self.assertIn('"Alice, Bob"', output)
        self.assertIn('"Charlie ""Chuck"""', output)

    def test_format_error(self) -> None:
        """Test formatting an error result."""
        result = DriverResult(error="Syntax error near 'SELECTT'")
        output = self.formatter.format(result, "table")
        self.assertIn("Error", output)
        self.assertIn("Syntax error", output)

    def test_format_unsupported(self) -> None:
        """Test formatting with unsupported format."""
        with self.assertRaises(ValueError):
            self.formatter.format(self.sample_result, "xml")

    def test_format_summary(self) -> None:
        """Test formatting a result summary."""
        output = self.formatter.format_summary(self.sample_result)
        self.assertIn("Rows: 3", output)
        self.assertIn("Columns: 3", output)
        self.assertIn("Time:", output)

    def test_format_summary_error(self) -> None:
        """Test formatting summary for error result."""
        result = DriverResult(error="test error")
        output = self.formatter.format_summary(result)
        self.assertIn("ERROR", output)

    def test_format_summary_with_lastrowid(self) -> None:
        """Test summary includes last row ID."""
        result = DriverResult(
            rowcount=1, lastrowid=42, elapsed_time=0.001
        )
        output = self.formatter.format_summary(result)
        self.assertIn("Last Row ID: 42", output)

    def test_format_dispatch_table(self) -> None:
        """Test format method dispatches to table formatter."""
        output = self.formatter.format(self.sample_result, "table")
        self.assertIn("+", output)

    def test_format_dispatch_json(self) -> None:
        """Test format method dispatches to JSON formatter."""
        output = self.formatter.format(self.sample_result, "json")
        data = json.loads(output)
        self.assertIsInstance(data, list)

    def test_format_dispatch_csv(self) -> None:
        """Test format method dispatches to CSV formatter."""
        output = self.formatter.format(self.sample_result, "csv")
        self.assertIn("id,name,age", output)

    def test_custom_max_col_width(self) -> None:
        """Test formatter with custom max column width."""
        formatter = ResultFormatter(max_col_width=10)
        result = DriverResult(
            columns=["very_long_column_name"],
            rows=[["very_long_value_that_should_be_truncated"]],
            rowcount=1,
        )
        output = formatter.format_table(result)
        # Column should be truncated
        self.assertIn("very_lon", output)

    def test_get_terminal_width(self) -> None:
        """Test terminal width detection."""
        width = ResultFormatter._get_terminal_width()
        self.assertGreater(width, 0)

    def test_build_separator(self) -> None:
        """Test separator line building."""
        sep = ResultFormatter._build_separator([5, 10, 3])
        self.assertEqual(sep, "+-------+------------+-----+")

    def test_build_row(self) -> None:
        """Test row line building."""
        row = ResultFormatter._build_row(["a", "b", "c"], [5, 10, 3])
        self.assertEqual(row, "| a     | b          | c   |")

    def test_format_cell_none(self) -> None:
        """Test formatting None cell value."""
        self.assertEqual(ResultFormatter._format_cell(None), "NULL")

    def test_format_cell_number(self) -> None:
        """Test formatting numeric cell value."""
        self.assertEqual(ResultFormatter._format_cell(42), "42")

    def test_format_cell_string(self) -> None:
        """Test formatting string cell value."""
        self.assertEqual(ResultFormatter._format_cell("hello"), "hello")

    def test_format_cell_bytes(self) -> None:
        """Test formatting bytes cell value."""
        self.assertEqual(ResultFormatter._format_cell(b"data"), "b'data'")

    def test_json_default_bytes(self) -> None:
        """Test JSON serialization of bytes."""
        result = self.formatter._json_default(b"hello")
        self.assertEqual(result, "hello")


if __name__ == "__main__":
    unittest.main()
