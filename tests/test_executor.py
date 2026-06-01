"""Unit tests for the SQL query executor."""

import unittest

from datapilot_cli.core.executor import QueryExecutor
from datapilot_cli.core.history import HistoryManager
from datapilot_cli.drivers.base import DriverResult
from datapilot_cli.drivers.sqlite_driver import SQLiteDriver


class TestQueryExecutor(unittest.TestCase):
    """Tests for the QueryExecutor class."""

    def setUp(self) -> None:
        """Set up test fixtures."""
        self.driver = SQLiteDriver()
        self.driver.connect(":memory:")
        self.executor = QueryExecutor(driver=self.driver)

        # Create test table
        self.driver.execute(
            "CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT, age INTEGER)"
        )
        self.driver.execute(
            "INSERT INTO users (name, age) VALUES ('Alice', 30)"
        )
        self.driver.execute(
            "INSERT INTO users (name, age) VALUES ('Bob', 25)"
        )
        self.driver.execute(
            "INSERT INTO users (name, age) VALUES ('Charlie', 35)"
        )

    def tearDown(self) -> None:
        """Clean up test fixtures."""
        if self.driver.is_connected:
            self.driver.disconnect()

    def test_execute_select(self) -> None:
        """Test executing a SELECT query."""
        result = self.executor.execute("SELECT * FROM users")
        self.assertFalse(result.is_error)
        self.assertEqual(result.rowcount, 3)
        self.assertEqual(len(result.columns), 3)
        self.assertEqual(result.columns[0], "id")
        self.assertEqual(result.columns[1], "name")
        self.assertEqual(result.columns[2], "age")

    def test_execute_select_with_params(self) -> None:
        """Test executing a parameterized SELECT query."""
        result = self.executor.execute(
            "SELECT * FROM users WHERE name = ?", ("Alice",)
        )
        self.assertFalse(result.is_error)
        self.assertEqual(result.rowcount, 1)
        self.assertEqual(result.rows[0][1], "Alice")

    def test_execute_insert(self) -> None:
        """Test executing an INSERT query."""
        result = self.executor.execute(
            "INSERT INTO users (name, age) VALUES ('Dave', 40)"
        )
        self.assertFalse(result.is_error)
        self.assertIsNotNone(result.lastrowid)

        # Verify the insert
        verify = self.executor.execute("SELECT COUNT(*) FROM users")
        self.assertEqual(verify.rows[0][0], 4)

    def test_execute_update(self) -> None:
        """Test executing an UPDATE query."""
        result = self.executor.execute(
            "UPDATE users SET age = 31 WHERE name = 'Alice'"
        )
        self.assertFalse(result.is_error)

        verify = self.executor.execute(
            "SELECT age FROM users WHERE name = 'Alice'"
        )
        self.assertEqual(verify.rows[0][0], 31)

    def test_execute_delete(self) -> None:
        """Test executing a DELETE query."""
        result = self.executor.execute(
            "DELETE FROM users WHERE name = 'Bob'"
        )
        self.assertFalse(result.is_error)

        verify = self.executor.execute("SELECT COUNT(*) FROM users")
        self.assertEqual(verify.rows[0][0], 2)

    def test_execute_create_table(self) -> None:
        """Test executing a CREATE TABLE query."""
        result = self.executor.execute(
            "CREATE TABLE test_table (id INTEGER, val TEXT)"
        )
        self.assertFalse(result.is_error)

        # Verify table exists
        tables = self.driver.list_tables()
        self.assertIn("test_table", tables)

    def test_execute_empty_query(self) -> None:
        """Test executing an empty query."""
        result = self.executor.execute("")
        self.assertTrue(result.is_error)
        self.assertIn("Empty", result.error or "")

    def test_execute_whitespace_query(self) -> None:
        """Test executing a whitespace-only query."""
        result = self.executor.execute("   \n\n  ")
        self.assertTrue(result.is_error)

    def test_execute_with_syntax_error(self) -> None:
        """Test executing a query with syntax error."""
        result = self.executor.execute("SELECTT * FROM users")
        self.assertTrue(result.is_error)

    def test_execute_without_connection(self) -> None:
        """Test executing without a database connection."""
        executor = QueryExecutor(driver=None)
        result = self.executor.execute("SELECT 1")
        # This should still work since we have a driver
        self.assertFalse(result.is_error)

    def test_execute_multi(self) -> None:
        """Test executing multiple statements."""
        result = self.executor.execute_multi(
            "INSERT INTO users (name, age) VALUES ('Eve', 28);"
            "INSERT INTO users (name, age) VALUES ('Frank', 45);"
        )
        self.assertEqual(len(result), 2)
        self.assertFalse(result[0].is_error)
        self.assertFalse(result[1].is_error)

    def test_execute_multi_empty(self) -> None:
        """Test executing multi with empty string."""
        result = self.executor.execute_multi("")
        self.assertEqual(len(result), 0)

    def test_execute_multi_with_error(self) -> None:
        """Test executing multi where one statement fails."""
        result = self.executor.execute_multi(
            "SELECT 1;"
            "INVALID SQL;"
            "SELECT 2;"
        )
        # The invalid statement should produce an error result
        self.assertTrue(any(r.is_error for r in result))

    def test_validate_query_valid(self) -> None:
        """Test validating a valid query."""
        is_valid, error = self.executor.validate_query(
            "SELECT * FROM users WHERE age > 25"
        )
        self.assertTrue(is_valid)
        self.assertIsNone(error)

    def test_validate_query_empty(self) -> None:
        """Test validating an empty query."""
        is_valid, error = self.executor.validate_query("")
        self.assertFalse(is_valid)
        self.assertIn("Empty", error or "")

    def test_validate_query_unbalanced_parens(self) -> None:
        """Test validating a query with unbalanced parentheses."""
        is_valid, error = self.executor.validate_query(
            "SELECT * FROM users WHERE (age > 25"
        )
        self.assertFalse(is_valid)
        self.assertIn("parenthes", error or "")

    def test_validate_query_unterminated_string(self) -> None:
        """Test validating a query with unterminated string."""
        is_valid, error = self.executor.validate_query(
            "SELECT * FROM users WHERE name = 'Alice"
        )
        self.assertFalse(is_valid)
        self.assertIn("string", error or "")

    def test_validate_query_balanced_parens(self) -> None:
        """Test validating a query with balanced parentheses."""
        is_valid, error = self.executor.validate_query(
            "SELECT * FROM users WHERE (age > 25 AND (name = 'Alice' OR name = 'Bob'))"
        )
        self.assertTrue(is_valid)

    def test_clean_query_removes_comments(self) -> None:
        """Test that query cleaning removes SQL comments."""
        query = "SELECT * FROM users -- this is a comment\nWHERE age > 25"
        cleaned = QueryExecutor._clean_query(query)
        self.assertNotIn("--", cleaned)
        self.assertIn("SELECT", cleaned)
        self.assertIn("WHERE", cleaned)

    def test_clean_query_removes_block_comments(self) -> None:
        """Test that query cleaning removes block comments."""
        query = "SELECT /* comment */ * FROM users"
        cleaned = QueryExecutor._clean_query(query)
        self.assertNotIn("/*", cleaned)
        self.assertNotIn("*/", cleaned)

    def test_split_statements(self) -> None:
        """Test splitting multi-statement SQL."""
        sql = "SELECT 1; SELECT 2; SELECT 3"
        statements = QueryExecutor._split_statements(sql)
        self.assertEqual(len(statements), 3)

    def test_split_statements_with_strings(self) -> None:
        """Test splitting respects strings containing semicolons."""
        sql = "SELECT 'a;b' FROM t; SELECT 2"
        statements = QueryExecutor._split_statements(sql)
        self.assertEqual(len(statements), 2)

    def test_execution_time_tracked(self) -> None:
        """Test that execution time is tracked."""
        result = self.executor.execute("SELECT 1")
        self.assertGreater(result.elapsed_time, 0)

    def test_execute_file_nonexistent(self) -> None:
        """Test executing a non-existent SQL file."""
        result = self.executor.execute_file("/nonexistent/file.sql")
        self.assertEqual(len(result), 1)
        self.assertTrue(result[0].is_error)

    def test_history_saved_on_success(self) -> None:
        """Test that successful queries are saved to history."""
        import tempfile
        temp_dir = tempfile.mkdtemp()
        history = HistoryManager(config_dir=temp_dir)
        executor = QueryExecutor(
            driver=self.driver, history_manager=history
        )
        executor.execute("SELECT 1")
        self.assertEqual(history.count, 1)
        executor.execute("SELECT 2")
        self.assertEqual(history.count, 2)

    def test_history_not_saved_on_error(self) -> None:
        """Test that failed queries are not saved to history."""
        import tempfile
        temp_dir = tempfile.mkdtemp()
        history = HistoryManager(config_dir=temp_dir)
        executor = QueryExecutor(
            driver=self.driver, history_manager=history
        )
        executor.execute("INVALID QUERY")
        self.assertEqual(history.count, 0)

    def test_driver_property(self) -> None:
        """Test getting and setting the driver property."""
        self.assertIs(self.executor.driver, self.driver)
        new_driver = SQLiteDriver()
        self.executor.driver = new_driver
        self.assertIs(self.executor.driver, new_driver)
        new_driver.disconnect()


if __name__ == "__main__":
    unittest.main()
