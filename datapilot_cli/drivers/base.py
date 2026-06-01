"""
Abstract base driver for DataPilot-CLI.

All database drivers must inherit from BaseDriver and implement
the required methods for database operations.
"""

from __future__ import annotations

import abc
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple


@dataclass
class DriverResult:
    """Represents the result of a database query execution.

    Attributes:
        columns: List of column names in the result set.
        rows: List of row data, where each row is a list of values.
        rowcount: Number of rows affected or returned.
        description: Optional description of the result set.
        lastrowid: ID of the last inserted row, if applicable.
        elapsed_time: Execution time in seconds.
        error: Error message if the query failed, None otherwise.
    """

    columns: List[str] = field(default_factory=list)
    rows: List[List[Any]] = field(default_factory=list)
    rowcount: int = 0
    description: Optional[str] = None
    lastrowid: Optional[int] = None
    elapsed_time: float = 0.0
    error: Optional[str] = None

    @property
    def is_error(self) -> bool:
        """Check if the result represents an error."""
        return self.error is not None

    @property
    def as_dicts(self) -> List[Dict[str, Any]]:
        """Convert rows to list of dictionaries using column names."""
        return [dict(zip(self.columns, row)) for row in self.rows]

    def __bool__(self) -> bool:
        """A result is truthy if it has no error."""
        return not self.is_error


class BaseDriver(abc.ABC):
    """Abstract base class for all database drivers.

    Every database driver must implement these methods to provide
    a consistent interface for database operations.
    """

    @abc.abstractmethod
    def connect(self, connection_string: str, **kwargs: Any) -> None:
        """Establish a connection to the database.

        Args:
            connection_string: Database connection string.
            **kwargs: Additional connection parameters.
        """
        raise NotImplementedError

    @abc.abstractmethod
    def disconnect(self) -> None:
        """Close the database connection and release resources."""
        raise NotImplementedError

    @abc.abstractmethod
    def execute(
        self,
        query: str,
        params: Optional[Tuple[Any, ...]] = None,
    ) -> DriverResult:
        """Execute a SQL query and return the result.

        Args:
            query: SQL query string to execute.
            params: Optional parameter tuple for parameterized queries.

        Returns:
            DriverResult containing the query results or error.
        """
        raise NotImplementedError

    @abc.abstractmethod
    def execute_many(
        self,
        query: str,
        params_list: List[Tuple[Any, ...]],
    ) -> DriverResult:
        """Execute a SQL query with multiple parameter sets.

        Args:
            query: SQL query string to execute.
            params_list: List of parameter tuples.

        Returns:
            DriverResult containing the aggregated results or error.
        """
        raise NotImplementedError

    @abc.abstractmethod
    def list_tables(self) -> List[str]:
        """List all tables in the connected database.

        Returns:
            List of table names.
        """
        raise NotImplementedError

    @abc.abstractmethod
    def describe_table(self, table_name: str) -> List[Dict[str, Any]]:
        """Get column information for a specific table.

        Args:
            table_name: Name of the table to describe.

        Returns:
            List of dictionaries containing column information.
        """
        raise NotImplementedError

    @abc.abstractmethod
    def list_indexes(self, table_name: str) -> List[Dict[str, Any]]:
        """List all indexes for a specific table.

        Args:
            table_name: Name of the table.

        Returns:
            List of dictionaries containing index information.
        """
        raise NotImplementedError

    @property
    @abc.abstractmethod
    def is_connected(self) -> bool:
        """Check if the driver is currently connected to a database.

        Returns:
            True if connected, False otherwise.
        """
        raise NotImplementedError

    @property
    @abc.abstractmethod
    def database_name(self) -> str:
        """Get the name of the currently connected database.

        Returns:
            Database name string.
        """
        raise NotImplementedError

    @property
    @abc.abstractmethod
    def driver_name(self) -> str:
        """Get the name of this driver.

        Returns:
            Driver name string (e.g., 'sqlite', 'mysql', 'postgresql').
        """
        raise NotImplementedError

    def begin_transaction(self) -> None:
        """Begin a database transaction.

        Default implementation does nothing. Override for drivers
        that require explicit transaction management.
        """
        pass

    def commit(self) -> None:
        """Commit the current transaction.

        Default implementation does nothing. Override for drivers
        that require explicit transaction management.
        """
        pass

    def rollback(self) -> None:
        """Rollback the current transaction.

        Default implementation does nothing. Override for drivers
        that require explicit transaction management.
        """
        pass
