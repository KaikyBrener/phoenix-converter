"""Consistent backups of the SQLite database, and restoring one.

Copying phoenix.db with a file copy is not safe while the app has it open in WAL mode (recent
changes may still be in phoenix.db-wal). SQLite's online backup API is used instead: each backup
is a single, complete, self-contained database file.
"""

import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Optional

from loguru import logger

BACKUP_PREFIX = "phoenix-"


def backup_database(connection: sqlite3.Connection, destination: Path) -> Path:
    """Write a consistent copy of the open database to ``destination``"""
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    target = sqlite3.connect(str(destination))
    try:
        connection.backup(target)
    finally:
        target.close()
    return destination


def _has_user_data(connection: sqlite3.Connection) -> bool:
    row = connection.execute(
        "SELECT count(*) FROM sqlite_master WHERE type = 'table' AND name = 'migrations'"
    ).fetchone()
    return bool(row and row[0])


def rotate_backups(backup_dir: Path, keep: int) -> None:
    """Delete the oldest backups, keeping the ``keep`` most recent ones"""
    backups = sorted(Path(backup_dir).glob(f"{BACKUP_PREFIX}*.db"))
    for old in backups[:-keep] if keep > 0 else backups:
        try:
            old.unlink()
        except OSError as e:
            logger.warning(f"Não foi possível remover o backup antigo {old}: {e}")


def startup_backup(connection: sqlite3.Connection, backup_dir: Path, keep: int) -> Optional[Path]:
    """Back up an existing database when the app starts, before any migration runs.

    A brand-new (empty) database is not backed up. Returns the backup path, if one was made.
    """
    if not _has_user_data(connection):
        return None
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    path = backup_database(connection, Path(backup_dir) / f"{BACKUP_PREFIX}{stamp}.db")
    rotate_backups(backup_dir, keep)
    logger.info(f"Backup do banco de dados: {path}")
    return path


def restore_database(backup_path: Path, database_path: Path, backup_dir: Path) -> Path:
    """Replace the database with ``backup_path``. The app must be closed.

    The backup is checked first (opens, passes integrity_check, is a PHOENIX database). The
    current database is itself backed up before being replaced, so a restore can be undone.
    Returns the path of that safety copy. Raises ValueError for an invalid backup.
    """
    backup_path, database_path = Path(backup_path), Path(database_path)
    if not backup_path.is_file():
        raise ValueError(f"Backup não encontrado: {backup_path}")
    try:
        # as_uri() escapes spaces, %, # and ? (e.g. C:\Users\Dguard Analytics\...)
        source = sqlite3.connect(f"{backup_path.resolve().as_uri()}?mode=ro", uri=True)
    except sqlite3.Error as e:
        raise ValueError(f"Backup inválido: {e}")
    try:
        try:
            ok = source.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
            is_phoenix = _has_user_data(source)
        except sqlite3.Error as e:
            raise ValueError(f"Backup inválido: {e}")
        if not ok or not is_phoenix:
            raise ValueError("O arquivo não é um backup válido do PHOENIX Converter")

        target = sqlite3.connect(str(database_path))
        try:
            stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
            safety = backup_database(target, Path(backup_dir) / f"antes-de-restaurar-{stamp}.db")
            source.backup(target)  # through SQLite, so the -wal/-shm files stay consistent
        finally:
            target.close()
    finally:
        source.close()
    logger.info(f"Banco restaurado de {backup_path}; cópia do anterior em {safety}")
    return safety
