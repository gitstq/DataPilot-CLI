"""
SQL editor component for DataPilot-CLI TUI.

Provides a multi-line SQL editor with basic syntax highlighting,
auto-completion, and line number display.
"""

from __future__ import annotations

import sys
from typing import List, Optional, Tuple


# ANSI color codes for syntax highlighting
class _Colors:
    """ANSI escape codes for terminal colors."""

    RESET = "\033[0m"
    BOLD = "\033[1m"
    DIM = "\033[2m"
    UNDERLINE = "\033[4m"

    # Foreground colors
    BLACK = "\033[30m"
    RED = "\033[31m"
    GREEN = "\033[32m"
    YELLOW = "\033[33m"
    BLUE = "\033[34m"
    MAGENTA = "\033[35m"
    CYAN = "\033[36m"
    WHITE = "\033[37m"
    BRIGHT_BLACK = "\033[90m"
    BRIGHT_RED = "\033[91m"
    BRIGHT_GREEN = "\033[92m"
    BRIGHT_YELLOW = "\033[93m"
    BRIGHT_BLUE = "\033[94m"
    BRIGHT_MAGENTA = "\033[95m"
    BRIGHT_CYAN = "\033[96m"
    BRIGHT_WHITE = "\033[97m"


# SQL keywords for highlighting
_HIGHLIGHT_KEYWORDS = {
    "SELECT", "FROM", "WHERE", "INSERT", "INTO", "VALUES",
    "UPDATE", "SET", "DELETE", "CREATE", "ALTER", "DROP",
    "TABLE", "INDEX", "VIEW", "TRIGGER", "DATABASE",
    "AND", "OR", "NOT", "IN", "BETWEEN", "LIKE", "IS",
    "NULL", "EXISTS", "ORDER", "BY", "GROUP", "HAVING",
    "LIMIT", "OFFSET", "JOIN", "INNER", "LEFT", "RIGHT",
    "FULL", "OUTER", "CROSS", "ON", "UNION", "INTERSECT",
    "EXCEPT", "AS", "DISTINCT", "CASE", "WHEN", "THEN",
    "ELSE", "END", "ASC", "DESC", "PRIMARY", "KEY",
    "FOREIGN", "REFERENCES", "CHECK", "DEFAULT",
    "CONSTRAINT", "UNIQUE", "INTEGER", "TEXT", "REAL",
    "BLOB", "VARCHAR", "INT", "FLOAT", "COMMIT", "ROLLBACK",
    "BEGIN", "WITH", "RECURSIVE", "PRAGMA", "EXPLAIN",
    "COUNT", "SUM", "AVG", "MIN", "MAX", "IF", "IFNULL",
    "COALESCE", "CAST", "TEMPORARY", "TEMP", "REPLACE",
    "ABORT", "FAIL", "IGNORE", "GLOB", "REGEXP", "MATCH",
    "NATURAL", "USING", "OVER", "PARTITION", "ROWS",
    "WINDOW", "VACUUM", "ATTACH", "DETACH",
}


class SQLEditor:
    """Multi-line SQL editor with syntax highlighting.

    Features:
    - Line number display
    - SQL keyword syntax highlighting
    - Multi-line editing support
    - Cursor navigation
    - Auto-indentation

    Note: This is a basic implementation for non-curses mode.
    The curses-based TUI dashboard provides a more interactive
    editing experience.
    """

    def __init__(self, prompt: str = "sql> ") -> None:
        """Initialize the SQL editor.

        Args:
            prompt: Input prompt string.
        """
        self._prompt = prompt
        self._buffer: List[str] = []
        self._cursor_row: int = 0
        self._cursor_col: int = 0
        self._history_index: int = -1
        self._completion_candidates: List[str] = []
        self._completion_index: int = 0

    @property
    def buffer(self) -> List[str]:
        """Get the editor buffer (list of lines)."""
        return self._buffer

    @property
    def text(self) -> str:
        """Get the full text content of the editor."""
        return "\n".join(self._buffer)

    @property
    def is_empty(self) -> bool:
        """Check if the editor buffer is empty."""
        return len(self._buffer) == 0 or all(
            line.strip() == "" for line in self._buffer
        )

    def set_text(self, text: str) -> None:
        """Set the editor content.

        Args:
            text: Text content to set.
        """
        self._buffer = text.split("\n") if text else []
        self._cursor_row = len(self._buffer) - 1
        self._cursor_col = len(self._buffer[-1]) if self._buffer else 0

    def clear(self) -> None:
        """Clear the editor buffer."""
        self._buffer = []
        self._cursor_row = 0
        self._cursor_col = 0

    def highlight_line(self, line: str) -> str:
        """Apply syntax highlighting to a single line.

        Args:
            line: Raw SQL line.

        Returns:
            Line with ANSI color codes for highlighting.
        """
        import re

        # Highlight strings first (single and double quoted)
        result = line

        # Highlight SQL keywords
        def _highlight_keyword(match: object) -> str:
            word = str(match.group(0))
            if word.upper() in _HIGHLIGHT_KEYWORDS:
                return f"{_Colors.BRIGHT_CYAN}{_Colors.BOLD}{word.upper()}{_Colors.RESET}"
            return word

        # Tokenize and highlight
        tokens = re.findall(
            r"'[^']*'|\"[^\"]*\"|--[^\n]*|/\*[\s\S]*?\*/|\b\w+\b|[^\w\s]",
            result,
        )
        highlighted_parts: List[str] = []
        for token in tokens:
            if token.startswith("'") or token.startswith('"'):
                highlighted_parts.append(
                    f"{_Colors.BRIGHT_GREEN}{token}{_Colors.RESET}"
                )
            elif token.startswith("--") or token.startswith("/*"):
                highlighted_parts.append(
                    f"{_Colors.BRIGHT_BLACK}{token}{_Colors.RESET}"
                )
            elif token.upper() in _HIGHLIGHT_KEYWORDS:
                highlighted_parts.append(
                    f"{_Colors.BRIGHT_CYAN}{_Colors.BOLD}"
                    f"{token.upper()}{_Colors.RESET}"
                )
            elif token.upper() in ("NULL", "TRUE", "FALSE"):
                highlighted_parts.append(
                    f"{_Colors.BRIGHT_YELLOW}{token.upper()}{_Colors.RESET}"
                )
            elif re.match(r"^\d+(\.\d+)?$", token):
                highlighted_parts.append(
                    f"{_Colors.BRIGHT_MAGENTA}{token}{_Colors.RESET}"
                )
            else:
                highlighted_parts.append(token)

        return "".join(highlighted_parts)

    def format_with_line_numbers(
        self,
        max_lines: int = 10,
        highlight: bool = True,
    ) -> str:
        """Format the buffer content with line numbers.

        Args:
            max_lines: Maximum number of lines to show.
            highlight: Whether to apply syntax highlighting.

        Returns:
            Formatted string with line numbers.
        """
        lines = self._buffer[:max_lines]
        if not lines:
            return "(empty)"

        # Calculate line number width
        num_width = len(str(len(lines)))
        formatted_lines: List[str] = []

        for i, line in enumerate(lines, 1):
            line_num = f"{i:>{num_width}}"
            display_line = self.highlight_line(line) if highlight else line
            formatted_lines.append(
                f"  {_Colors.DIM}{line_num}{_Colors.RESET} | {display_line}"
            )

        if len(self._buffer) > max_lines:
            formatted_lines.append(
                f"  {_Colors.DIM}... ({len(self._buffer) - max_lines} more lines){_Colors.RESET}"
            )

        return "\n".join(formatted_lines)

    def read_multiline_input(self) -> str:
        """Read multi-line SQL input from stdin.

        Supports:
        - Multi-line input (empty line to finish)
        - Semicolon to end statement
        - Special commands: .quit, .clear, .help

        Returns:
            The complete SQL input string, or empty string for commands.
        """
        lines: List[str] = []

        # First line with prompt
        try:
            first_line = input(self._prompt)
        except (EOFError, KeyboardInterrupt):
            return ""

        if first_line.strip() == "":
            return ""

        # Handle dot commands
        if first_line.strip().startswith("."):
            return self._handle_dot_command(first_line.strip())

        lines.append(first_line)

        # Continue reading if the line doesn't end with semicolon
        while not first_line.rstrip().endswith(";"):
            try:
                continuation = input("...> ")
            except (EOFError, KeyboardInterrupt):
                break

            if continuation.strip() == "":
                break

            lines.append(continuation)

            if continuation.rstrip().endswith(";"):
                break

        return "\n".join(lines)

    @staticmethod
    def _handle_dot_command(command: str) -> str:
        """Handle dot-commands in the editor.

        Args:
            command: Dot command string.

        Returns:
            Empty string (commands are handled internally).
        """
        cmd = command.lower().strip()
        if cmd == ".quit" or cmd == ".exit":
            raise SystemExit(0)
        elif cmd == ".clear":
            return ""
        elif cmd == ".help":
            print("Commands: .quit, .clear, .help")
            print("End SQL with semicolon (;) or empty line")
        return ""
