"""
Connection manager for DataPilot-CLI.

Manages database connections, connection pools, and saved connection profiles.
Connection profiles are stored in JSON format at ~/.datapilot/profiles.json.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Dict, List, Optional

from datapilot_cli.drivers.base import BaseDriver
from datapilot_cli.drivers.sqlite_driver import SQLiteDriver


class ConnectionProfile:
    """Represents a saved database connection profile.

    Attributes:
        name: Human-readable profile name.
        driver: Database driver type (e.g., 'sqlite').
        connection_string: Database connection string.
        options: Additional connection options.
    """

    def __init__(
        self,
        name: str,
        driver: str = "sqlite",
        connection_string: str = "",
        options: Optional[Dict[str, Any]] = None,
    ) -> None:
        """Initialize a connection profile.

        Args:
            name: Profile name.
            driver: Driver type.
            connection_string: Connection string.
            options: Additional options dictionary.
        """
        self.name = name
        self.driver = driver
        self.connection_string = connection_string
        self.options = options or {}

    def to_dict(self) -> Dict[str, Any]:
        """Serialize the profile to a dictionary."""
        return {
            "name": self.name,
            "driver": self.driver,
            "connection_string": self.connection_string,
            "options": self.options,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> ConnectionProfile:
        """Create a profile from a dictionary."""
        return cls(
            name=data.get("name", ""),
            driver=data.get("driver", "sqlite"),
            connection_string=data.get("connection_string", ""),
            options=data.get("options", {}),
        )

    def __eq__(self, other: object) -> bool:
        """Check equality based on name."""
        if not isinstance(other, ConnectionProfile):
            return NotImplemented
        return self.name == other.name

    def __repr__(self) -> str:
        return f"ConnectionProfile(name={self.name!r}, driver={self.driver!r})"


class ConnectionManager:
    """Manages database connections and profiles.

    Handles:
    - Creating and storing connection profiles
    - Opening and closing database connections
    - Maintaining a simple connection pool
    - Loading/saving profiles from disk
    """

    _DRIVER_MAP: Dict[str, type] = {
        "sqlite": SQLiteDriver,
    }

    def __init__(self, config_dir: Optional[str] = None) -> None:
        """Initialize the connection manager.

        Args:
            config_dir: Path to configuration directory.
                Defaults to ~/.datapilot/
        """
        if config_dir:
            self._config_dir = Path(config_dir)
        else:
            self._config_dir = Path.home() / ".datapilot"

        self._profiles_file = self._config_dir / "profiles.json"
        self._profiles: Dict[str, ConnectionProfile] = {}
        self._active_connection: Optional[BaseDriver] = None
        self._active_profile_name: Optional[str] = None

        # Ensure config directory exists
        self._config_dir.mkdir(parents=True, exist_ok=True)

        # Load saved profiles
        self._load_profiles()

    def _load_profiles(self) -> None:
        """Load connection profiles from disk."""
        if self._profiles_file.exists():
            try:
                data = json.loads(self._profiles_file.read_text(encoding="utf-8"))
                for profile_data in data.get("profiles", []):
                    profile = ConnectionProfile.from_dict(profile_data)
                    self._profiles[profile.name] = profile
            except (json.JSONDecodeError, KeyError, OSError):
                pass

    def _save_profiles(self) -> None:
        """Save connection profiles to disk."""
        data = {
            "profiles": [p.to_dict() for p in self._profiles.values()]
        }
        try:
            self._profiles_file.write_text(
                json.dumps(data, indent=2, ensure_ascii=False),
                encoding="utf-8",
            )
        except OSError:
            pass

    def add_profile(self, profile: ConnectionProfile) -> None:
        """Add or update a connection profile.

        Args:
            profile: The connection profile to save.
        """
        self._profiles[profile.name] = profile
        self._save_profiles()

    def remove_profile(self, name: str) -> bool:
        """Remove a saved connection profile.

        Args:
            name: Profile name to remove.

        Returns:
            True if the profile was found and removed, False otherwise.
        """
        if name in self._profiles:
            del self._profiles[name]
            self._save_profiles()
            return True
        return False

    def get_profile(self, name: str) -> Optional[ConnectionProfile]:
        """Get a connection profile by name.

        Args:
            name: Profile name.

        Returns:
            ConnectionProfile if found, None otherwise.
        """
        return self._profiles.get(name)

    def list_profiles(self) -> List[ConnectionProfile]:
        """List all saved connection profiles.

        Returns:
            List of ConnectionProfile objects.
        """
        return list(self._profiles.values())

    def connect(
        self,
        connection_string: str,
        driver: str = "sqlite",
        profile_name: Optional[str] = None,
        **kwargs: Any,
    ) -> BaseDriver:
        """Connect to a database.

        Args:
            connection_string: Database connection string.
            driver: Driver type to use.
            profile_name: Optional profile name to associate.
            **kwargs: Additional connection options.

        Returns:
            The connected driver instance.

        Raises:
            ValueError: If the driver type is not supported.
        """
        # Disconnect any existing connection
        if self._active_connection:
            self._active_connection.disconnect()

        driver_class = self._DRIVER_MAP.get(driver)
        if not driver_class:
            raise ValueError(
                f"Unsupported driver: {driver}. "
                f"Supported drivers: {list(self._DRIVER_MAP.keys())}"
            )

        instance = driver_class()
        instance.connect(connection_string, **kwargs)

        self._active_connection = instance
        self._active_profile_name = profile_name

        return instance

    def connect_profile(self, name: str) -> BaseDriver:
        """Connect using a saved profile.

        Args:
            name: Profile name.

        Returns:
            The connected driver instance.

        Raises:
            KeyError: If the profile is not found.
            ValueError: If the driver type is not supported.
        """
        profile = self._profiles.get(name)
        if not profile:
            raise KeyError(f"Profile not found: {name}")

        return self.connect(
            connection_string=profile.connection_string,
            driver=profile.driver,
            profile_name=profile.name,
            **profile.options,
        )

    def disconnect(self) -> None:
        """Disconnect the active connection."""
        if self._active_connection:
            self._active_connection.disconnect()
            self._active_connection = None
            self._active_profile_name = None

    @property
    def active_connection(self) -> Optional[BaseDriver]:
        """Get the currently active connection driver."""
        return self._active_connection

    @property
    def active_profile_name(self) -> Optional[str]:
        """Get the name of the active profile."""
        return self._active_profile_name

    @property
    def is_connected(self) -> bool:
        """Check if there is an active connection."""
        return (
            self._active_connection is not None
            and self._active_connection.is_connected
        )

    def register_driver(self, name: str, driver_class: type) -> None:
        """Register a new database driver.

        Args:
            name: Driver name.
            driver_class: Driver class (must inherit from BaseDriver).
        """
        self._DRIVER_MAP[name] = driver_class

    @classmethod
    def get_supported_drivers(cls) -> List[str]:
        """Get list of supported driver names.

        Returns:
            List of driver name strings.
        """
        return list(cls._DRIVER_MAP.keys())
