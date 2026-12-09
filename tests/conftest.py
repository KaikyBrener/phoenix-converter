"""Pytest configuration and fixtures"""

import pytest
import sys
from pathlib import Path

from PySide6.QtWidgets import QApplication

# Add project root to path
PROJECT_ROOT = Path(__file__).parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


@pytest.fixture
def temp_dir(tmp_path):
    """Create temporary directory for tests"""
    return tmp_path


@pytest.fixture
def sample_video(temp_dir):
    """Create sample video file for tests"""
    video_file = temp_dir / "sample.mp4"
    video_file.write_bytes(b"FAKE_VIDEO_DATA")
    return video_file


@pytest.fixture(scope="session")
def qapp():
    """Create a Qt application for widget tests."""
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


@pytest.fixture(autouse=True)
def plenty_of_disk_space(monkeypatch):
    """Report 500 GB free to every test.

    The 2 GB rule is tested on its own in test_project_consistency.py. Flow tests must not depend
    on how full the developer's drive is (a Windows PC with 1,9 GB free on C: failed them).
    """
    from collections import namedtuple
    Usage = namedtuple("Usage", "total used free")
    gb = 1024 ** 3
    monkeypatch.setattr("shutil.disk_usage", lambda _path: Usage(600 * gb, 100 * gb, 500 * gb))


@pytest.fixture(autouse=True)
def isolated_database(tmp_path, monkeypatch):
    """Point the DatabaseManager singleton at a temporary SQLite file for every test.

    Widgets such as ConversionPage build their own controllers, which open DatabaseManager():
    without this the suite created and wrote the project's real phoenix.db.
    """
    from app.database import database_manager as module

    db_dir = tmp_path / "db"
    db_dir.mkdir()
    monkeypatch.setattr(module, "DATABASE_DIR", db_dir)
    monkeypatch.setattr(module, "DATABASE_BACKUP_DIR", db_dir / "backups")
    monkeypatch.setattr(module.DatabaseManager, "_instance", None)
    yield db_dir
    instance = module.DatabaseManager._instance
    if instance is not None:
        instance.close()


@pytest.fixture
def fresh_state_manager():
    """ConversionStateManager singleton with an empty queue for the test."""
    from app.services.state_manager import ConversionStateManager

    ConversionStateManager._instance = None
    yield ConversionStateManager()
    ConversionStateManager._instance = None


@pytest.fixture
def controller(qapp, tmp_path, monkeypatch, fresh_state_manager):
    """ConversionController wired to a temporary SQLite database."""
    import sqlite3
    from app.controllers import conversion_controller as module

    connection = sqlite3.connect(str(tmp_path / "history.db"))

    class FakeDatabaseManager:
        def get_connection(self):
            return connection

    monkeypatch.setattr(module, "DatabaseManager", FakeDatabaseManager)
    yield module.ConversionController()
    connection.close()
