"""
Logging utility for DataPilot-CLI.

Provides a simple logging interface using Python's standard
logging module with configurable levels and output formats.
"""

from __future__ import annotations

import logging
import os
import sys
from pathlib import Path
from typing import Optional


# Log format template
LOG_FORMAT = "%(asctime)s [%(levelname)s] %(name)s: %(message)s"
LOG_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"

# Module-level logger
_logger: Optional[logging.Logger] = None


def get_logger(
    name: str = "datapilot",
    level: Optional[str] = None,
    log_file: Optional[str] = None,
) -> logging.Logger:
    """Get or create a configured logger instance.

    Args:
        name: Logger name.
        level: Log level string (DEBUG, INFO, WARNING, ERROR, CRITICAL).
            Defaults to WARNING.
        log_file: Optional file path for file logging.
            If None, logs only to stderr.

    Returns:
        Configured logger instance.
    """
    global _logger

    if _logger and name == "datapilot":
        return _logger

    logger = logging.getLogger(name)

    # Set level
    if level:
        log_level = getattr(logging, level.upper(), logging.WARNING)
    else:
        log_level = logging.WARNING

    logger.setLevel(log_level)

    # Avoid duplicate handlers
    if not logger.handlers:
        # Console handler
        console_handler = logging.StreamHandler(sys.stderr)
        console_handler.setLevel(log_level)
        console_formatter = logging.Formatter(LOG_FORMAT, LOG_DATE_FORMAT)
        console_handler.setFormatter(console_formatter)
        logger.addHandler(console_handler)

        # File handler (optional)
        if log_file:
            log_path = Path(log_file)
            log_path.parent.mkdir(parents=True, exist_ok=True)
            file_handler = logging.FileHandler(
                log_path, encoding="utf-8"
            )
            file_handler.setLevel(log_level)
            file_formatter = logging.Formatter(LOG_FORMAT, LOG_DATE_FORMAT)
            file_handler.setFormatter(file_formatter)
            logger.addHandler(file_handler)

    if name == "datapilot":
        _logger = logger

    return logger


class Logger:
    """Simple logger wrapper for DataPilot-CLI.

    Provides convenience methods for logging at different levels.

    Usage:
        logger = Logger()
        logger.info("Connection established")
        logger.error("Query failed", detail=str(exc))
    """

    def __init__(
        self,
        name: str = "datapilot",
        level: Optional[str] = None,
        log_file: Optional[str] = None,
    ) -> None:
        """Initialize the logger.

        Args:
            name: Logger name.
            level: Log level string.
            log_file: Optional log file path.
        """
        self._logger = get_logger(name, level, log_file)

    def debug(self, message: str, **kwargs: object) -> None:
        """Log a debug message.

        Args:
            message: Log message.
            **kwargs: Additional context (appended to message).
        """
        self._logger.debug(self._format_message(message, kwargs))

    def info(self, message: str, **kwargs: object) -> None:
        """Log an info message.

        Args:
            message: Log message.
            **kwargs: Additional context (appended to message).
        """
        self._logger.info(self._format_message(message, kwargs))

    def warning(self, message: str, **kwargs: object) -> None:
        """Log a warning message.

        Args:
            message: Log message.
            **kwargs: Additional context (appended to message).
        """
        self._logger.warning(self._format_message(message, kwargs))

    def error(self, message: str, **kwargs: object) -> None:
        """Log an error message.

        Args:
            message: Log message.
            **kwargs: Additional context (appended to message).
        """
        self._logger.error(self._format_message(message, kwargs))

    def critical(self, message: str, **kwargs: object) -> None:
        """Log a critical message.

        Args:
            message: Log message.
            **kwargs: Additional context (appended to message).
        """
        self._logger.critical(self._format_message(message, kwargs))

    @staticmethod
    def _format_message(message: str, kwargs: object) -> str:
        """Format a log message with optional context.

        Args:
            message: Base message.
            kwargs: Additional key-value pairs.

        Returns:
            Formatted message string.
        """
        if kwargs:
            parts = [f"{k}={v}" for k, v in kwargs.items()]
            return f"{message} | {' '.join(parts)}"
        return message

    def set_level(self, level: str) -> None:
        """Set the logging level.

        Args:
            level: Level string (DEBUG, INFO, WARNING, ERROR, CRITICAL).
        """
        log_level = getattr(logging, level.upper(), logging.WARNING)
        self._logger.setLevel(log_level)
        for handler in self._logger.handlers:
            handler.setLevel(log_level)
