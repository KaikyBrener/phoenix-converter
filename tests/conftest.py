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
