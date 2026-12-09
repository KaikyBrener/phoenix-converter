"""Backups, restore and migrations of the SQLite database (audit F03/F04)."""

import sqlite3

import pytest

from app.database import migrations
from app.database.backup import backup_database, restore_database, rotate_backups, startup_backup
from app.database.migrations import pending_migrations, run_migrations
from app.utils.exceptions import DatabaseException


def _wal_db(path):
    connection = sqlite3.connect(str(path))
    connection.execute("PRAGMA journal_mode=WAL")
    run_migrations(connection)
    return connection


def _add_conversion(connection, name):
    connection.execute("INSERT INTO conversions (input_path, output_path, output_format, state) "
                       "VALUES (?, ?, 'mp4', 'completed')", (name, name + ".mp4"))
    connection.commit()


def _names(path):
    connection = sqlite3.connect(str(path))
    try:
        return [row[0] for row in connection.execute("SELECT input_path FROM conversions ORDER BY id")]
    finally:
        connection.close()


# ---- backup -------------------------------------------------------------------------

def test_backup_of_an_open_wal_database_has_the_latest_data(tmp_path):
    connection = _wal_db(tmp_path / "phoenix.db")
    _add_conversion(connection, "a")  # still in phoenix.db-wal: a file copy would miss it

    backup = backup_database(connection, tmp_path / "copy.db")

    assert _names(backup) == ["a"]
    connection.close()


def test_startup_backup_skips_a_new_database_and_rotates_old_ones(tmp_path):
    backups = tmp_path / "backups"
    empty = sqlite3.connect(str(tmp_path / "new.db"))
    assert startup_backup(empty, backups, keep=3) is None

    connection = _wal_db(tmp_path / "phoenix.db")
    for _ in range(5):
        startup_backup(connection, backups, keep=3)

    assert len(list(backups.glob("phoenix-*.db"))) == 3
    connection.close()


def test_rotate_keeps_the_most_recent(tmp_path):
    backups = tmp_path / "backups"
    backups.mkdir()
    for stamp in ("20260101", "20260102", "20260103"):
        (backups / f"phoenix-{stamp}.db").write_bytes(b"")
    rotate_backups(backups, keep=1)
    assert [p.name for p in backups.iterdir()] == ["phoenix-20260103.db"]


def test_database_manager_backs_up_an_existing_database_on_start(isolated_database):
    from app.database.database_manager import DatabaseManager

    DatabaseManager()  # first start: new database, nothing to back up
    _add_conversion(DatabaseManager().get_connection(), "a")
    DatabaseManager().close()
    DatabaseManager._instance = None

    DatabaseManager()  # second start

    (backup,) = (isolated_database / "backups").glob("phoenix-*.db")
    assert _names(backup) == ["a"]


# ---- restore ------------------------------------------------------------------------

def test_restore_brings_back_the_backup_and_keeps_a_safety_copy(tmp_path):
    db = tmp_path / "phoenix.db"
    connection = _wal_db(db)
    _add_conversion(connection, "a")
    backup = backup_database(connection, tmp_path / "backups" / "phoenix-1.db")
    _add_conversion(connection, "b")
    connection.close()

    safety = restore_database(backup, db, tmp_path / "backups")

    assert _names(db) == ["a"]
    assert _names(safety) == ["a", "b"]


@pytest.mark.parametrize("content", [b"not a database", None])
def test_restore_refuses_an_invalid_backup_and_changes_nothing(tmp_path, content):
    db = tmp_path / "phoenix.db"
    connection = _wal_db(db)
    _add_conversion(connection, "a")
    connection.close()
    bad = tmp_path / "bad.db"
    if content is None:  # a valid SQLite file that is not a PHOENIX database
        sqlite3.connect(str(bad)).execute("CREATE TABLE x (y)").connection.close()
    else:
        bad.write_bytes(content)

    with pytest.raises(ValueError):
        restore_database(bad, db, tmp_path / "backups")
    assert _names(db) == ["a"]


def test_restore_works_with_spaces_and_url_characters_in_the_path(tmp_path):
    folder = tmp_path / "Dguard Analytics 100% #1"
    folder.mkdir()
    db = folder / "phoenix.db"
    connection = _wal_db(db)
    _add_conversion(connection, "a")
    backup = backup_database(connection, folder / "backups" / "phoenix-1.db")
    _add_conversion(connection, "b")
    connection.close()

    restore_database(backup, db, folder / "backups")

    assert _names(db) == ["a"]


def test_restore_option_is_wired_in_main():
    from pathlib import Path
    main = (Path(__file__).parent.parent / "main.py").read_text(encoding="utf-8")
    assert '"--restore-db" in sys.argv' in main


# ---- migrations ---------------------------------------------------------------------

def test_database_from_version_1_0_0_opens_without_changes(tmp_path):
    """The schema did not change since 1.0.0: an old database only needs no pending migration."""
    connection = _wal_db(tmp_path / "phoenix.db")
    _add_conversion(connection, "old")
    assert pending_migrations(connection) == []

    run_migrations(connection)

    assert _names(tmp_path / "phoenix.db") == ["old"]
    connection.close()


def test_new_migration_is_applied_to_an_old_database(tmp_path, monkeypatch):
    connection = _wal_db(tmp_path / "phoenix.db")
    _add_conversion(connection, "old")
    monkeypatch.setattr(migrations, "MIGRATIONS", migrations.MIGRATIONS + [
        ("006_add_note", lambda c: c.execute("ALTER TABLE conversions ADD COLUMN note TEXT")),
    ])
    assert pending_migrations(connection) == ["006_add_note"]

    run_migrations(connection)

    columns = [row[1] for row in connection.execute("PRAGMA table_info(conversions)")]
    assert "note" in columns and pending_migrations(connection) == []
    assert _names(tmp_path / "phoenix.db") == ["old"]
    connection.close()


def test_failed_migration_is_rolled_back_and_not_recorded(tmp_path, monkeypatch):
    connection = _wal_db(tmp_path / "phoenix.db")

    def broken(c):
        c.execute("CREATE TABLE half_done (x)")
        c.execute("ALTER TABLE conversions ADD COLUMN note TEXT")
        raise RuntimeError("boom")

    monkeypatch.setattr(migrations, "MIGRATIONS", migrations.MIGRATIONS + [("006_broken", broken)])

    with pytest.raises(DatabaseException):
        run_migrations(connection)

    tables = [row[0] for row in connection.execute("SELECT name FROM sqlite_master")]
    columns = [row[1] for row in connection.execute("PRAGMA table_info(conversions)")]
    assert "half_done" not in tables and "note" not in columns
    assert pending_migrations(connection) == ["006_broken"]
    connection.close()


def test_database_from_a_newer_version_is_refused(tmp_path):
    connection = _wal_db(tmp_path / "phoenix.db")
    connection.execute("INSERT INTO migrations (name) VALUES ('099_from_the_future')")
    connection.commit()

    with pytest.raises(DatabaseException, match="mais nova"):
        run_migrations(connection)
    connection.close()
