"""Tests for DatabaseManager backup/restore and recovery of interrupted tasks."""

import sqlite3
import pytest

import app.database.database_manager as db_module
import app.utils.constants as constants
from app.database.database_manager import DatabaseManager
from app.repositories.conversion_repository import ConversionRepository
from app.models.conversion_model import ConversionHistory
from app.utils.constants import ConversionState


@pytest.fixture
def isolated_db(tmp_path, monkeypatch):
    """
    A DatabaseManager instance pointed at a throwaway file/dir, with the
    singleton state reset before and after so this test doesn't leak into
    (or get polluted by) other tests/modules using DatabaseManager().
    """
    monkeypatch.setattr(constants, "DATABASE_DIR", tmp_path)
    monkeypatch.setattr(db_module, "DATABASE_DIR", tmp_path)

    DatabaseManager._instance = None
    DatabaseManager._connection = None

    manager = DatabaseManager()
    yield manager

    manager.close()
    DatabaseManager._instance = None
    DatabaseManager._connection = None


def _insert_sample_row(manager: DatabaseManager, input_path="/tmp/a.mp4", state=ConversionState.PROCESSING.value) -> int:
    repo = ConversionRepository(manager.get_connection())
    history = ConversionHistory(
        input_path=input_path,
        output_path="/tmp/a_out.mp4",
        output_format="mp4",
        state=state,
    )
    return repo.insert(history)


class TestBackupRestore:
    def test_backup_creates_file(self, isolated_db, tmp_path):
        _insert_sample_row(isolated_db)
        backup_dir = tmp_path / "backups"
        backup_path = isolated_db.backup_database(backup_dir)
        assert backup_path.exists()
        assert backup_path.stat().st_size > 0

    def test_backup_contains_same_data_as_source(self, isolated_db, tmp_path):
        _insert_sample_row(isolated_db, input_path="/tmp/original.mp4")
        backup_path = isolated_db.backup_database(tmp_path / "backups")

        check_conn = sqlite3.connect(str(backup_path))
        try:
            rows = check_conn.execute("SELECT input_path FROM conversions").fetchall()
        finally:
            check_conn.close()
        assert ("/tmp/original.mp4",) in rows

    def test_restore_recovers_lost_data(self, isolated_db, tmp_path):
        _insert_sample_row(isolated_db, input_path="/tmp/before_loss.mp4")
        backup_path = isolated_db.backup_database(tmp_path / "backups")

        # Simulate data loss / corruption: wipe the conversions table.
        conn = isolated_db.get_connection()
        conn.execute("DELETE FROM conversions")
        conn.commit()
        rows_after_delete = conn.execute("SELECT * FROM conversions").fetchall()
        assert rows_after_delete == []

        isolated_db.restore_database(backup_path)

        conn = isolated_db.get_connection()
        rows_after_restore = conn.execute("SELECT input_path FROM conversions").fetchall()
        assert ("/tmp/before_loss.mp4",) in rows_after_restore

    def test_restore_rejects_invalid_backup_file(self, isolated_db, tmp_path):
        bogus = tmp_path / "not_a_database.bak"
        bogus.write_text("this is definitely not a sqlite file")

        from app.utils.exceptions import DatabaseException
        with pytest.raises(DatabaseException):
            isolated_db.restore_database(bogus)

        # The live database must still be usable after a rejected restore.
        conn = isolated_db.get_connection()
        conn.execute("SELECT 1")

    def test_restore_missing_file_raises(self, isolated_db, tmp_path):
        from app.utils.exceptions import DatabaseException
        with pytest.raises(DatabaseException):
            isolated_db.restore_database(tmp_path / "does_not_exist.bak")


class TestRecoveryAfterCrash:
    """
    'Recuperação' here means: after an unclean shutdown, tasks left in
    PROCESSING state in the database (because the app never got to mark
    them completed/failed) must be discoverable so the app can requeue or
    flag them on next startup - not any UI behaviour.
    """

    def test_interrupted_tasks_are_queryable_by_state(self, isolated_db):
        _insert_sample_row(isolated_db, input_path="/tmp/finished.mp4", state=ConversionState.COMPLETED.value)
        _insert_sample_row(isolated_db, input_path="/tmp/interrupted_1.mp4", state=ConversionState.PROCESSING.value)
        _insert_sample_row(isolated_db, input_path="/tmp/interrupted_2.mp4", state=ConversionState.PROCESSING.value)

        repo = ConversionRepository(isolated_db.get_connection())
        stuck = repo.get_by_state(ConversionState.PROCESSING.value)

        stuck_paths = {h.input_path for h in stuck}
        assert stuck_paths == {"/tmp/interrupted_1.mp4", "/tmp/interrupted_2.mp4"}

    def test_no_interrupted_tasks_when_all_terminal(self, isolated_db):
        _insert_sample_row(isolated_db, state=ConversionState.COMPLETED.value)
        _insert_sample_row(isolated_db, state=ConversionState.FAILED.value)

        repo = ConversionRepository(isolated_db.get_connection())
        stuck = repo.get_by_state(ConversionState.PROCESSING.value)
        assert stuck == []
