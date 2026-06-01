"""Unit tests for the connection manager."""

import json
import os
import tempfile
import unittest
from pathlib import Path

from datapilot_cli.core.connection import (
    ConnectionManager,
    ConnectionProfile,
)
from datapilot_cli.drivers.sqlite_driver import SQLiteDriver


class TestConnectionProfile(unittest.TestCase):
    """Tests for the ConnectionProfile class."""

    def test_create_profile(self) -> None:
        """Test creating a connection profile."""
        profile = ConnectionProfile(
            name="test_db",
            driver="sqlite",
            connection_string="sqlite:///test.db",
        )
        self.assertEqual(profile.name, "test_db")
        self.assertEqual(profile.driver, "sqlite")
        self.assertEqual(profile.connection_string, "sqlite:///test.db")

    def test_to_dict(self) -> None:
        """Test serializing a profile to dictionary."""
        profile = ConnectionProfile(
            name="test",
            driver="sqlite",
            connection_string="sqlite:///test.db",
            options={"wal_mode": True},
        )
        data = profile.to_dict()
        self.assertEqual(data["name"], "test")
        self.assertEqual(data["driver"], "sqlite")
        self.assertEqual(data["connection_string"], "sqlite:///test.db")
        self.assertTrue(data["options"]["wal_mode"])

    def test_from_dict(self) -> None:
        """Test creating a profile from dictionary."""
        data = {
            "name": "mydb",
            "driver": "sqlite",
            "connection_string": "sqlite:///my.db",
            "options": {"timeout": 10},
        }
        profile = ConnectionProfile.from_dict(data)
        self.assertEqual(profile.name, "mydb")
        self.assertEqual(profile.driver, "sqlite")
        self.assertEqual(profile.options["timeout"], 10)

    def test_equality(self) -> None:
        """Test profile equality comparison."""
        p1 = ConnectionProfile(name="test", driver="sqlite", connection_string="a")
        p2 = ConnectionProfile(name="test", driver="sqlite", connection_string="b")
        p3 = ConnectionProfile(name="other", driver="sqlite", connection_string="a")
        self.assertEqual(p1, p2)
        self.assertNotEqual(p1, p3)

    def test_repr(self) -> None:
        """Test profile string representation."""
        profile = ConnectionProfile(name="test", driver="sqlite")
        self.assertIn("test", repr(profile))
        self.assertIn("sqlite", repr(profile))


class TestConnectionManager(unittest.TestCase):
    """Tests for the ConnectionManager class."""

    def setUp(self) -> None:
        """Set up test fixtures."""
        self.temp_dir = tempfile.mkdtemp()
        self.conn_mgr = ConnectionManager(config_dir=self.temp_dir)

    def tearDown(self) -> None:
        """Clean up test fixtures."""
        self.conn_mgr.disconnect()
        # Remove temp files
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_init_creates_config_dir(self) -> None:
        """Test that initialization creates the config directory."""
        self.assertTrue(Path(self.temp_dir).exists())

    def test_add_and_get_profile(self) -> None:
        """Test adding and retrieving a profile."""
        profile = ConnectionProfile(
            name="test_db",
            driver="sqlite",
            connection_string="sqlite:///test.db",
        )
        self.conn_mgr.add_profile(profile)
        retrieved = self.conn_mgr.get_profile("test_db")
        self.assertIsNotNone(retrieved)
        self.assertEqual(retrieved.name, "test_db")

    def test_remove_profile(self) -> None:
        """Test removing a profile."""
        profile = ConnectionProfile(name="test", driver="sqlite", connection_string="a")
        self.conn_mgr.add_profile(profile)
        self.assertTrue(self.conn_mgr.remove_profile("test"))
        self.assertIsNone(self.conn_mgr.get_profile("test"))

    def test_remove_nonexistent_profile(self) -> None:
        """Test removing a profile that doesn't exist."""
        self.assertFalse(self.conn_mgr.remove_profile("nonexistent"))

    def test_list_profiles(self) -> None:
        """Test listing profiles."""
        for i in range(3):
            profile = ConnectionProfile(
                name=f"db_{i}",
                driver="sqlite",
                connection_string=f"sqlite:///db_{i}.db",
            )
            self.conn_mgr.add_profile(profile)

        profiles = self.conn_mgr.list_profiles()
        self.assertEqual(len(profiles), 3)

    def test_profiles_persist_to_disk(self) -> None:
        """Test that profiles are saved to and loaded from disk."""
        profile = ConnectionProfile(
            name="persist_test",
            driver="sqlite",
            connection_string="sqlite:///persist.db",
        )
        self.conn_mgr.add_profile(profile)

        # Create a new manager with the same config dir
        new_mgr = ConnectionManager(config_dir=self.temp_dir)
        retrieved = new_mgr.get_profile("persist_test")
        self.assertIsNotNone(retrieved)
        self.assertEqual(retrieved.connection_string, "sqlite:///persist.db")
        new_mgr.disconnect()

    def test_connect_sqlite_memory(self) -> None:
        """Test connecting to an in-memory SQLite database."""
        driver = self.conn_mgr.connect(":memory:")
        self.assertTrue(self.conn_mgr.is_connected)
        self.assertEqual(driver.driver_name, "sqlite")
        self.assertEqual(driver.database_name, ":memory:")

    def test_connect_sqlite_file(self) -> None:
        """Test connecting to a file-based SQLite database."""
        db_path = os.path.join(self.temp_dir, "test.db")
        driver = self.conn_mgr.connect(f"sqlite:///{db_path}")
        self.assertTrue(self.conn_mgr.is_connected)
        self.assertTrue(os.path.exists(db_path))
        self.conn_mgr.disconnect()

    def test_connect_with_connection_string(self) -> None:
        """Test connecting with full connection string."""
        driver = self.conn_mgr.connect("sqlite:///:memory:")
        self.assertTrue(driver.is_connected)
        self.conn_mgr.disconnect()

    def test_disconnect(self) -> None:
        """Test disconnecting from a database."""
        self.conn_mgr.connect(":memory:")
        self.assertTrue(self.conn_mgr.is_connected)
        self.conn_mgr.disconnect()
        self.assertFalse(self.conn_mgr.is_connected)

    def test_connect_replaces_existing(self) -> None:
        """Test that connecting replaces an existing connection."""
        self.conn_mgr.connect(":memory:")
        self.conn_mgr.connect(":memory:")
        self.assertTrue(self.conn_mgr.is_connected)

    def test_connect_profile(self) -> None:
        """Test connecting using a saved profile."""
        profile = ConnectionProfile(
            name="mem_db",
            driver="sqlite",
            connection_string=":memory:",
        )
        self.conn_mgr.add_profile(profile)
        driver = self.conn_mgr.connect_profile("mem_db")
        self.assertTrue(self.conn_mgr.is_connected)
        self.conn_mgr.disconnect()

    def test_connect_profile_not_found(self) -> None:
        """Test connecting with a non-existent profile."""
        with self.assertRaises(KeyError):
            self.conn_mgr.connect_profile("nonexistent")

    def test_unsupported_driver(self) -> None:
        """Test connecting with an unsupported driver type."""
        with self.assertRaises(ValueError):
            self.conn_mgr.connect(":memory:", driver="postgresql")

    def test_get_supported_drivers(self) -> None:
        """Test listing supported drivers."""
        drivers = ConnectionManager.get_supported_drivers()
        self.assertIn("sqlite", drivers)

    def test_register_driver(self) -> None:
        """Test registering a custom driver."""
        class CustomDriver:
            pass

        self.conn_mgr.register_driver("custom", CustomDriver)
        drivers = ConnectionManager.get_supported_drivers()
        self.assertIn("custom", drivers)

    def test_active_profile_name(self) -> None:
        """Test tracking active profile name."""
        self.conn_mgr.connect(":memory:", profile_name="test_profile")
        self.assertEqual(self.conn_mgr.active_profile_name, "test_profile")
        self.conn_mgr.disconnect()
        self.assertIsNone(self.conn_mgr.active_profile_name)


if __name__ == "__main__":
    unittest.main()
