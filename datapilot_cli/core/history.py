"""
Query history manager for DataPilot-CLI.

Manages SQL query history with persistent storage, search,
and size limiting. History is saved to ~/.datapilot/history.json.
"""

from __future__ import annotations

import json
import os
import time
from pathlib import Path
from typing import Any, Dict, List, Optional


class HistoryEntry:
    """Represents a single query history entry.

    Attributes:
        query: The SQL query string.
        timestamp: Unix timestamp when the query was executed.
        elapsed_time: Execution time in seconds.
        row_count: Number of rows affected/returned.
        database: Database name or identifier.
        success: Whether the query executed successfully.
    """

    def __init__(
        self,
        query: str,
        timestamp: Optional[float] = None,
        elapsed_time: float = 0.0,
        row_count: int = 0,
        database: str = "",
        success: bool = True,
    ) -> None:
        """Initialize a history entry.

        Args:
            query: SQL query string.
            timestamp: Execution timestamp. Defaults to now.
            elapsed_time: Query execution time.
            row_count: Number of rows.
            database: Database identifier.
            success: Whether the query succeeded.
        """
        self.query = query
        self.timestamp = timestamp or time.time()
        self.elapsed_time = elapsed_time
        self.row_count = row_count
        self.database = database
        self.success = success

    def to_dict(self) -> Dict[str, Any]:
        """Serialize the entry to a dictionary."""
        return {
            "query": self.query,
            "timestamp": self.timestamp,
            "elapsed_time": self.elapsed_time,
            "row_count": self.row_count,
            "database": self.database,
            "success": self.success,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> HistoryEntry:
        """Create a history entry from a dictionary."""
        return cls(
            query=data.get("query", ""),
            timestamp=data.get("timestamp"),
            elapsed_time=data.get("elapsed_time", 0.0),
            row_count=data.get("row_count", 0),
            database=data.get("database", ""),
            success=data.get("success", True),
        )

    @property
    def time_str(self) -> str:
        """Get a human-readable timestamp string."""
        if self.timestamp:
            return time.strftime(
                "%Y-%m-%d %H:%M:%S",
                time.localtime(self.timestamp),
            )
        return "unknown"


class HistoryManager:
    """Manages SQL query history with persistent storage.

    Features:
    - Save/load history from JSON file
    - Search history by keyword
    - Limit history size (default: 1000 entries)
    - Track execution metadata per query
    """

    DEFAULT_MAX_SIZE = 1000

    def __init__(
        self,
        config_dir: Optional[str] = None,
        max_size: int = DEFAULT_MAX_SIZE,
    ) -> None:
        """Initialize the history manager.

        Args:
            config_dir: Path to configuration directory.
                Defaults to ~/.datapilot/
            max_size: Maximum number of history entries to keep.
        """
        if config_dir:
            self._config_dir = Path(config_dir)
        else:
            self._config_dir = Path.home() / ".datapilot"

        self._history_file = self._config_dir / "history.json"
        self._max_size = max_size
        self._entries: List[HistoryEntry] = []

        # Ensure config directory exists
        self._config_dir.mkdir(parents=True, exist_ok=True)

        # Load saved history
        self._load()

    def _load(self) -> None:
        """Load history entries from disk."""
        if self._history_file.exists():
            try:
                data = json.loads(
                    self._history_file.read_text(encoding="utf-8")
                )
                entries = data.get("history", [])
                self._entries = [
                    HistoryEntry.from_dict(e) for e in entries
                ]
            except (json.JSONDecodeError, KeyError, OSError):
                self._entries = []

    def _save(self) -> None:
        """Save history entries to disk."""
        data = {
            "history": [e.to_dict() for e in self._entries[-self._max_size:]]
        }
        try:
            self._history_file.write_text(
                json.dumps(data, indent=2, ensure_ascii=False),
                encoding="utf-8",
            )
        except OSError:
            pass

    def add_query(
        self,
        query: str,
        elapsed_time: float = 0.0,
        row_count: int = 0,
        database: str = "",
        success: bool = True,
    ) -> HistoryEntry:
        """Add a query to the history.

        Args:
            query: SQL query string.
            elapsed_time: Execution time in seconds.
            row_count: Number of rows.
            database: Database identifier.
            success: Whether the query succeeded.

        Returns:
            The created HistoryEntry.
        """
        entry = HistoryEntry(
            query=query,
            elapsed_time=elapsed_time,
            row_count=row_count,
            database=database,
            success=success,
        )
        self._entries.append(entry)

        # Trim if exceeding max size
        if len(self._entries) > self._max_size:
            self._entries = self._entries[-self._max_size:]

        self._save()
        return entry

    def search(self, keyword: str, limit: int = 50) -> List[HistoryEntry]:
        """Search history by keyword.

        Args:
            keyword: Search keyword (case-insensitive).
            limit: Maximum number of results.

        Returns:
            List of matching HistoryEntry objects, most recent first.
        """
        keyword_lower = keyword.lower()
        matches = [
            e for e in reversed(self._entries)
            if keyword_lower in e.query.lower()
        ]
        return matches[:limit]

    def get_recent(self, limit: int = 20) -> List[HistoryEntry]:
        """Get the most recent history entries.

        Args:
            limit: Maximum number of entries.

        Returns:
            List of recent HistoryEntry objects.
        """
        return list(reversed(self._entries[-limit:]))

    def get_entry(self, index: int) -> Optional[HistoryEntry]:
        """Get a history entry by index (0-based from oldest).

        Args:
            index: Entry index.

        Returns:
            HistoryEntry if found, None otherwise.
        """
        if 0 <= index < len(self._entries):
            return self._entries[index]
        return None

    def clear(self) -> None:
        """Clear all history entries."""
        self._entries = []
        self._save()

    @property
    def count(self) -> int:
        """Get the number of history entries."""
        return len(self._entries)

    @property
    def all_queries(self) -> List[str]:
        """Get all query strings from history."""
        return [e.query for e in self._entries]
