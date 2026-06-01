"""
SQL auto-completion engine for DataPilot-CLI.

Provides intelligent SQL keyword, table name, and column name completion
with case-insensitive matching and history-based suggestions.
"""

from __future__ import annotations

import re
from typing import Dict, List, Optional, Set, Tuple

# Standard SQL keywords for auto-completion
SQL_KEYWORDS: Set[str] = {
    # DML
    "SELECT", "FROM", "WHERE", "INSERT", "INTO", "VALUES", "UPDATE", "SET",
    "DELETE", "REPLACE", "MERGE",
    # DDL
    "CREATE", "ALTER", "DROP", "TRUNCATE", "RENAME",
    # DCL
    "GRANT", "REVOKE",
    # TCL
    "COMMIT", "ROLLBACK", "BEGIN", "SAVEPOINT", "RELEASE",
    # Clauses
    "AND", "OR", "NOT", "IN", "BETWEEN", "LIKE", "IS", "NULL",
    "EXISTS", "UNIQUE", "ALL", "ANY", "SOME",
    "ORDER", "BY", "GROUP", "HAVING", "LIMIT", "OFFSET",
    "JOIN", "INNER", "LEFT", "RIGHT", "FULL", "OUTER", "CROSS", "ON",
    "UNION", "INTERSECT", "EXCEPT", "AS",
    # Functions
    "COUNT", "SUM", "AVG", "MIN", "MAX", "ABS", "COALESCE",
    "IFNULL", "NULLIF", "LENGTH", "SUBSTR", "SUBSTRING", "TRIM",
    "UPPER", "LOWER", "REPLACE", "CAST", "TYPEOF",
    "ROUND", "RANDOM", "TOTAL", "GROUP_CONCAT",
    "HEX", "ZEROBLOB", "QUOTE", "UNICODE",
    "DATE", "TIME", "DATETIME", "STRFTIME",
    "JULIANDAY", "UNIXEPOCH",
    # Table types
    "TABLE", "INDEX", "VIEW", "TRIGGER", "DATABASE",
    "TEMPORARY", "TEMP", "IF", "NOT", "EXISTS",
    # Constraints
    "PRIMARY", "KEY", "FOREIGN", "REFERENCES", "CHECK",
    "DEFAULT", "AUTOINCREMENT", "CONSTRAINT", "UNIQUE",
    # Data types
    "INTEGER", "TEXT", "REAL", "BLOB", "NUMERIC", "BOOLEAN",
    "VARCHAR", "CHAR", "INT", "FLOAT", "DOUBLE", "BIGINT", "SMALLINT",
    # Other
    "DISTINCT", "CASE", "WHEN", "THEN", "ELSE", "END",
    "ASC", "DESC", "NULLS", "FIRST", "LAST",
    "OVER", "PARTITION", "ROWS", "RANGE", "UNBOUNDED", "PRECEDING",
    "FOLLOWING", "CURRENT", "ROW",
    "WITH", "RECURSIVE",
    "PRAGMA", "EXPLAIN", "QUERY", "PLAN",
    "ATTACH", "DETACH", "VACUUM", "ANALYZE",
    "REINDEX", "PROFILE",
    "NATURAL", "USING",
    "CONFLICT", "ABORT", "FAIL", "IGNORE", "GLOB",
    "REGEXP", "MATCH", "ESCAPE",
    "ISNULL", "NOTNULL",
    "ROWID", "OID",
    "LIKE", "GLOB", "REGEXP",
    "WINDOW",
}


class SQLCompleter:
    """SQL auto-completion engine.

    Provides context-aware completion for:
    - SQL keywords
    - Table names from connected database
    - Column names for known tables
    - Query history

    All matching is case-insensitive.
    """

    def __init__(self) -> None:
        """Initialize the SQL completer."""
        self._tables: List[str] = []
        self._columns: Dict[str, List[str]] = {}
        self._history_keywords: Set[str] = set()

    def set_schema(
        self,
        tables: List[str],
        columns: Optional[Dict[str, List[str]]] = None,
    ) -> None:
        """Set the database schema for completion.

        Args:
            tables: List of table names.
            columns: Optional mapping of table names to column names.
        """
        self._tables = [t.lower() for t in tables]
        self._columns = {}
        if columns:
            for table, cols in columns.items():
                self._columns[table.lower()] = [c.lower() for c in cols]

    def set_history(self, queries: List[str]) -> None:
        """Set query history for history-based suggestions.

        Args:
            queries: List of historical query strings.
        """
        keywords: Set[str] = set()
        for query in queries:
            # Extract significant words from history
            words = re.findall(r"\b[A-Za-z_][A-Za-z0-9_]*\b", query)
            keywords.update(w.upper() for w in words if len(w) > 2)
        self._history_keywords = keywords

    def complete(
        self,
        text: str,
        cursor_pos: Optional[int] = None,
    ) -> List[str]:
        """Get completion suggestions for the given text.

        Args:
            text: Current input text.
            cursor_pos: Position of cursor in text. Defaults to end.

        Returns:
            List of completion suggestions, sorted by relevance.
        """
        if cursor_pos is None:
            cursor_pos = len(text)

        # Extract the word being completed
        prefix = self._get_completion_prefix(text, cursor_pos)
        if not prefix:
            return []

        prefix_lower = prefix.lower()

        # Determine context for prioritizing completions
        context = self._detect_context(text[:cursor_pos])

        # Gather candidates from all sources
        candidates: List[Tuple[str, int]] = []  # (candidate, priority)

        # 1. SQL keywords (priority based on context)
        for kw in SQL_KEYWORDS:
            if kw.lower().startswith(prefix_lower):
                priority = 10 if kw.upper() in context else 5
                candidates.append((kw, priority))

        # 2. Table names
        for table in self._tables:
            if table.startswith(prefix_lower):
                candidates.append((table, 8))

        # 3. Column names (from all tables)
        for table, cols in self._columns.items():
            for col in cols:
                if col.startswith(prefix_lower):
                    candidates.append((col, 7))

        # 4. History-based suggestions
        for kw in self._history_keywords:
            if kw.lower().startswith(prefix_lower):
                candidates.append((kw, 3))

        # Sort by priority (descending) then alphabetically
        candidates.sort(key=lambda x: (-x[1], x[0]))

        # Return unique candidates
        seen: Set[str] = set()
        results: List[str] = []
        for candidate, _ in candidates:
            if candidate not in seen:
                seen.add(candidate)
                results.append(candidate)

        return results

    def get_keyword_help(self, keyword: str) -> Optional[str]:
        """Get help text for a SQL keyword.

        Args:
            keyword: SQL keyword to get help for.

        Returns:
            Help string or None if not found.
        """
        help_texts: Dict[str, str] = {
            "SELECT": "SELECT columns FROM table [WHERE condition] [GROUP BY] [ORDER BY] [LIMIT]",
            "INSERT": "INSERT INTO table (columns) VALUES (values)",
            "UPDATE": "UPDATE table SET column=value [WHERE condition]",
            "DELETE": "DELETE FROM table [WHERE condition]",
            "CREATE": "CREATE TABLE/INDEX/VIEW/TRIGGER name ...",
            "ALTER": "ALTER TABLE name ADD|DROP|RENAME COLUMN ...",
            "DROP": "DROP TABLE/INDEX/VIEW/TRIGGER [IF EXISTS] name",
            "JOIN": "JOIN table ON condition (INNER/LEFT/RIGHT/FULL/CROSS)",
            "PRAGMA": "PRAGMA database.table pragma_value",
            "EXPLAIN": "EXPLAIN [QUERY PLAN] SQL statement",
            "VACUUM": "VACUUM - Rebuild the database file",
        }
        return help_texts.get(keyword.upper())

    @staticmethod
    def _get_completion_prefix(text: str, cursor_pos: int) -> str:
        """Extract the word prefix being completed.

        Args:
            text: Full text.
            cursor_pos: Cursor position.

        Returns:
            The word prefix before the cursor.
        """
        before_cursor = text[:cursor_pos]
        match = re.search(r"\b([A-Za-z_][A-Za-z0-9_]*)$", before_cursor)
        return match.group(1) if match else ""

    @staticmethod
    def _detect_context(text: str) -> Set[str]:
        """Detect SQL context from the text before cursor.

        Identifies which clauses are active to prioritize completions.

        Args:
            text: SQL text before cursor.

        Returns:
            Set of context keywords.
        """
        context: Set[str] = set()
        text_upper = text.upper()

        # Detect active clauses
        if re.search(r"\bSELECT\b", text_upper):
            context.add("SELECT")
        if re.search(r"\bFROM\b", text_upper):
            context.add("FROM")
        if re.search(r"\bWHERE\b", text_upper):
            context.add("WHERE")
        if re.search(r"\bGROUP\s+BY\b", text_upper):
            context.add("GROUP BY")
        if re.search(r"\bORDER\s+BY\b", text_upper):
            context.add("ORDER BY")
        if re.search(r"\bINSERT\b", text_upper):
            context.add("INSERT")
        if re.search(r"\bUPDATE\b", text_upper):
            context.add("UPDATE")
        if re.search(r"\bDELETE\b", text_upper):
            context.add("DELETE")
        if re.search(r"\bCREATE\b", text_upper):
            context.add("CREATE")
        if re.search(r"\bALTER\b", text_upper):
            context.add("ALTER")
        if re.search(r"\bDROP\b", text_upper):
            context.add("DROP")
        if re.search(r"\bJOIN\b", text_upper):
            context.add("JOIN")
        if re.search(r"\bSET\b", text_upper):
            context.add("SET")
        if re.search(r"\bHAVING\b", text_upper):
            context.add("HAVING")
        if re.search(r"\bLIMIT\b", text_upper):
            context.add("LIMIT")

        return context
