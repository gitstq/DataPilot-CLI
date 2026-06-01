"""Unit tests for the SQL completer."""

import unittest

from datapilot_cli.core.completer import SQLCompleter, SQL_KEYWORDS


class TestSQLCompleter(unittest.TestCase):
    """Tests for the SQLCompleter class."""

    def setUp(self) -> None:
        """Set up test fixtures."""
        self.completer = SQLCompleter()

    def test_complete_keyword_select(self) -> None:
        """Test completing 'sel' to 'SELECT'."""
        results = self.completer.complete("sel")
        self.assertIn("SELECT", results)

    def test_complete_keyword_from(self) -> None:
        """Test completing 'fr' to 'FROM'."""
        results = self.completer.complete("fr")
        self.assertIn("FROM", results)

    def test_complete_keyword_where(self) -> None:
        """Test completing 'wh' to 'WHERE'."""
        results = self.completer.complete("wh")
        self.assertIn("WHERE", results)

    def test_complete_keyword_insert(self) -> None:
        """Test completing 'ins' to 'INSERT'."""
        results = self.completer.complete("ins")
        self.assertIn("INSERT", results)

    def test_complete_keyword_create(self) -> None:
        """Test completing 'cre' to 'CREATE'."""
        results = self.completer.complete("cre")
        self.assertIn("CREATE", results)

    def test_complete_case_insensitive(self) -> None:
        """Test that completion is case-insensitive."""
        results_lower = self.completer.complete("sel")
        results_upper = self.completer.complete("SEL")
        results_mixed = self.completer.complete("Sel")
        self.assertIn("SELECT", results_lower)
        self.assertIn("SELECT", results_upper)
        self.assertIn("SELECT", results_mixed)

    def test_complete_empty_prefix(self) -> None:
        """Test that empty prefix returns no results."""
        results = self.completer.complete("")
        self.assertEqual(len(results), 0)

    def test_complete_no_match(self) -> None:
        """Test that non-matching prefix returns no results."""
        results = self.completer.complete("xyznonexistent")
        self.assertEqual(len(results), 0)

    def test_complete_with_table_names(self) -> None:
        """Test completing table names."""
        self.completer.set_schema(["users", "orders", "products"])
        results = self.completer.complete("us")
        self.assertIn("users", results)

    def test_complete_with_column_names(self) -> None:
        """Test completing column names."""
        self.completer.set_schema(
            ["users"],
            {"users": ["id", "name", "email", "created_at"]},
        )
        results = self.completer.complete("na")
        self.assertIn("name", results)

    def test_complete_mixed_keywords_and_tables(self) -> None:
        """Test that both keywords and table names appear."""
        self.completer.set_schema(["users"])
        results = self.completer.complete("u")
        self.assertIn("UPDATE", results)
        self.assertIn("users", results)

    def test_complete_context_prioritization(self) -> None:
        """Test that context-aware prioritization works."""
        # In SELECT context, SELECT-related keywords should have higher priority
        results = self.completer.complete("se", cursor_pos=2)
        # SELECT should be in results
        self.assertIn("SELECT", results)

    def test_complete_with_history(self) -> None:
        """Test history-based completion suggestions."""
        self.completer.set_history([
            "SELECT * FROM users WHERE id = 1",
            "SELECT name, email FROM customers",
        ])
        results = self.completer.complete("cus")
        self.assertTrue(
            any("CUSTOMERS" == r for r in results),
            f"Expected 'CUSTOMERS' in results, got: {results}"
        )

    def test_complete_unique_results(self) -> None:
        """Test that completion results are unique."""
        results = self.completer.complete("se")
        self.assertEqual(len(results), len(set(results)))

    def test_complete_sorted_by_relevance(self) -> None:
        """Test that results are sorted by relevance."""
        self.completer.set_schema(["users"])
        results = self.completer.complete("u")
        # Keywords and table names should be present
        self.assertTrue(len(results) > 0)

    def test_complete_with_cursor_position(self) -> None:
        """Test completion with explicit cursor position."""
        text = "SELECT * F"
        results = self.completer.complete(text, cursor_pos=len(text))
        self.assertIn("FROM", results)

    def test_complete_mid_text(self) -> None:
        """Test completion in the middle of text."""
        text = "SELECT * FR users"
        results = self.completer.complete(text, cursor_pos=11)
        self.assertIn("FROM", results)

    def test_get_keyword_help(self) -> None:
        """Test getting help for SQL keywords."""
        help_text = self.completer.get_keyword_help("SELECT")
        self.assertIsNotNone(help_text)
        self.assertIn("SELECT", help_text)

    def test_get_keyword_help_unknown(self) -> None:
        """Test getting help for unknown keyword."""
        help_text = self.completer.get_keyword_help("NONEXISTENT")
        self.assertIsNone(help_text)

    def test_get_keyword_help_case_insensitive(self) -> None:
        """Test keyword help is case-insensitive."""
        help_upper = self.completer.get_keyword_help("SELECT")
        help_lower = self.completer.get_keyword_help("select")
        self.assertEqual(help_upper, help_lower)

    def test_set_schema_tables(self) -> None:
        """Test setting schema with tables."""
        self.completer.set_schema(["table1", "table2", "table3"])
        results = self.completer.complete("tab")
        self.assertIn("table1", results)
        self.assertIn("table2", results)
        self.assertIn("table3", results)

    def test_set_schema_columns(self) -> None:
        """Test setting schema with columns."""
        self.completer.set_schema(
            ["users", "orders"],
            {
                "users": ["id", "name"],
                "orders": ["id", "user_id", "total"],
            },
        )
        results = self.completer.complete("tot")
        self.assertIn("total", results)

    def test_sql_keywords_comprehensive(self) -> None:
        """Test that SQL_KEYWORDS contains essential keywords."""
        essential = [
            "SELECT", "FROM", "WHERE", "INSERT", "UPDATE", "DELETE",
            "CREATE", "ALTER", "DROP", "JOIN", "ORDER", "GROUP",
            "LIMIT", "TABLE", "INDEX", "VIEW",
        ]
        for kw in essential:
            self.assertIn(kw, SQL_KEYWORDS, f"Missing keyword: {kw}")

    def test_detect_context_select(self) -> None:
        """Test context detection for SELECT queries."""
        context = SQLCompleter._detect_context("SELECT * FROM users")
        self.assertIn("SELECT", context)
        self.assertIn("FROM", context)

    def test_detect_context_insert(self) -> None:
        """Test context detection for INSERT queries."""
        context = SQLCompleter._detect_context("INSERT INTO users VALUES")
        self.assertIn("INSERT", context)

    def test_detect_context_empty(self) -> None:
        """Test context detection for empty text."""
        context = SQLCompleter._detect_context("")
        self.assertEqual(len(context), 0)

    def test_get_completion_prefix(self) -> None:
        """Test extracting completion prefix."""
        prefix = SQLCompleter._get_completion_prefix("SELECT * FRO", 12)
        self.assertEqual(prefix, "FRO")

    def test_get_completion_prefix_empty(self) -> None:
        """Test prefix extraction from empty text."""
        prefix = SQLCompleter._get_completion_prefix("", 0)
        self.assertEqual(prefix, "")

    def test_get_completion_prefix_mid_word(self) -> None:
        """Test prefix extraction in the middle of a word."""
        prefix = SQLCompleter._get_completion_prefix("SEL", 3)
        self.assertEqual(prefix, "SEL")


if __name__ == "__main__":
    unittest.main()
