"""
Configuration manager for DataPilot-CLI.

Manages application configuration with support for
defaults, user overrides, and persistent storage.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, Optional


# Default configuration values
DEFAULT_CONFIG: Dict[str, Any] = {
    "default_driver": "sqlite",
    "default_format": "table",
    "history_size": 1000,
    "page_size": 20,
    "max_col_width": 50,
    "editor_prompt": "sql> ",
    "wal_mode": True,
    "timeout": 30.0,
    "theme": "default",
    "log_level": "WARNING",
    "auto_commit": True,
}


class ConfigManager:
    """Manages DataPilot-CLI configuration.

    Configuration is loaded from ~/.datapilot/config.json
    with fallback to default values for missing keys.

    Usage:
        config = ConfigManager()
        page_size = config.get("page_size")
        config.set("page_size", 50)
    """

    def __init__(self, config_dir: Optional[str] = None) -> None:
        """Initialize the configuration manager.

        Args:
            config_dir: Path to configuration directory.
                Defaults to ~/.datapilot/
        """
        if config_dir:
            self._config_dir = Path(config_dir)
        else:
            self._config_dir = Path.home() / ".datapilot"

        self._config_file = self._config_dir / "config.json"
        self._config: Dict[str, Any] = dict(DEFAULT_CONFIG)

        # Ensure config directory exists
        self._config_dir.mkdir(parents=True, exist_ok=True)

        # Load user configuration
        self._load()

    def _load(self) -> None:
        """Load configuration from disk, merging with defaults."""
        if self._config_file.exists():
            try:
                data = json.loads(
                    self._config_file.read_text(encoding="utf-8")
                )
                if isinstance(data, dict):
                    self._config.update(data)
            except (json.JSONDecodeError, OSError):
                pass

    def _save(self) -> None:
        """Save current configuration to disk."""
        try:
            self._config_file.write_text(
                json.dumps(self._config, indent=2, ensure_ascii=False),
                encoding="utf-8",
            )
        except OSError:
            pass

    def get(self, key: str, default: Optional[Any] = None) -> Any:
        """Get a configuration value.

        Args:
            key: Configuration key.
            default: Default value if key is not found.

        Returns:
            Configuration value.
        """
        return self._config.get(key, default)

    def set(self, key: str, value: Any) -> None:
        """Set a configuration value.

        Args:
            key: Configuration key.
            value: Configuration value.
        """
        self._config[key] = value
        self._save()

    def get_all(self) -> Dict[str, Any]:
        """Get all configuration values.

        Returns:
            Copy of the configuration dictionary.
        """
        return dict(self._config)

    def reset(self, key: Optional[str] = None) -> None:
        """Reset configuration to defaults.

        Args:
            key: Specific key to reset. If None, resets all.
        """
        if key:
            if key in DEFAULT_CONFIG:
                self._config[key] = DEFAULT_CONFIG[key]
        else:
            self._config = dict(DEFAULT_CONFIG)
        self._save()

    @property
    def config_dir(self) -> Path:
        """Get the configuration directory path."""
        return self._config_dir

    @property
    def config_file(self) -> Path:
        """Get the configuration file path."""
        return self._config_file
