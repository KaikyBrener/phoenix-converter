"""Database connection and management"""

import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Optional

from app.utils.constants import (
    DATABASE_NAME,
    DATABASE_DIR,
    DATABASE_TIMEOUT,
    DATABASE_CHECK_SAME_THREAD,
    DATABASE_JOURNAL_MODE,
)
from app.utils.exceptions import DatabaseException
from .migrations import run_migrations


def _adapt_datetime(value: datetime) -> str:
    """Serialize datetime objects for storage in TIMESTAMP columns"""
    return value.isoformat(sep=" ")


def _convert_timestamp(value: bytes) -> Optional[datetime]:
    """Deserialize TIMESTAMP columns back into datetime objects.

    Without this, sqlite3 returns raw strings for TIMESTAMP columns, which
    breaks any code (e.g. history filtering/serialization) that expects a
    real datetime (calls like .replace(tzinfo=...) or .isoformat()).
    """
    if not value:
        return None
    text = value.decode() if isinstance(value, bytes) else value
    try:
        return datetime.fromisoformat(text)
    except ValueError:
        return None


sqlite3.register_adapter(datetime, _adapt_datetime)
sqlite3.register_converter("TIMESTAMP", _convert_timestamp)


class DatabaseManager:
    """Singleton database manager"""
    
    _instance: Optional['DatabaseManager'] = None
    _connection: Optional[sqlite3.Connection] = None
    
    def __new__(cls) -> 'DatabaseManager':
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        """Initialize database manager"""
        if self._connection is None:
            self._initialize_connection()
    
    def _initialize_connection(self) -> None:
        """Initialize database connection"""
        try:
            db_path = DATABASE_DIR / DATABASE_NAME
            
            self._connection = sqlite3.connect(
                str(db_path),
                timeout=DATABASE_TIMEOUT,
                check_same_thread=DATABASE_CHECK_SAME_THREAD,
                detect_types=sqlite3.PARSE_DECLTYPES,
            )
            
            # Enable WAL mode for better concurrency
            self._connection.execute(f'PRAGMA journal_mode={DATABASE_JOURNAL_MODE}')
            self._connection.execute('PRAGMA synchronous=NORMAL')
            self._connection.execute('PRAGMA cache_size=10000')
            
            # Run migrations
            run_migrations(self._connection)
            
        except sqlite3.Error as e:
            raise DatabaseException(f"Erro ao conectar ao banco de dados: {e}")
    
    def get_connection(self) -> sqlite3.Connection:
        """Get database connection"""
        if self._connection is None:
            self._initialize_connection()
        return self._connection
    
    def close(self) -> None:
        """Close database connection"""
        if self._connection:
            self._connection.close()
            self._connection = None
    
    def commit(self) -> None:
        """Commit transaction"""
        if self._connection:
            self._connection.commit()
    
    def rollback(self) -> None:
        """Rollback transaction"""
        if self._connection:
            self._connection.rollback()

    def backup_database(self, backup_dir: Optional[Path] = None) -> Path:
        """
        Create a consistent backup of the live database using SQLite's
        native online backup API (sqlite3.Connection.backup). This is safe
        to call while the app is running and connections are open/in WAL
        mode, unlike a plain file copy which can capture a torn/partial
        write.

        Args:
            backup_dir: Destination directory. Defaults to BACKUPS_DIR.

        Returns:
            Path to the created backup file.

        Raises:
            DatabaseException: if the backup could not be created.
        """
        from app.utils.constants import BACKUPS_DIR

        target_dir = Path(backup_dir) if backup_dir else BACKUPS_DIR
        target_dir.mkdir(parents=True, exist_ok=True)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_path = target_dir / f"{DATABASE_NAME}.{timestamp}.bak"

        try:
            source_conn = self.get_connection()
            dest_conn = sqlite3.connect(str(backup_path))
            try:
                source_conn.backup(dest_conn)
            finally:
                dest_conn.close()
        except sqlite3.Error as e:
            raise DatabaseException(f"Erro ao criar backup do banco de dados: {e}")

        return backup_path

    def restore_database(self, backup_path: Path) -> None:
        """
        Restore the database from a backup file created by
        backup_database(). The current connection is closed, the live
        database file is replaced with the backup contents (via SQLite's
        backup API, target = live db), and the connection is reopened.

        Args:
            backup_path: Path to a .bak file produced by backup_database().

        Raises:
            DatabaseException: if the backup file is missing/invalid or the
                restore fails. On failure, the original database is left
                untouched.
        """
        backup_path = Path(backup_path)
        if not backup_path.exists():
            raise DatabaseException(f"Arquivo de backup não encontrado: {backup_path}")

        # Validate the backup is a real, readable SQLite database before
        # touching the live one.
        try:
            check_conn = sqlite3.connect(str(backup_path))
            try:
                check_conn.execute("PRAGMA integrity_check")
            finally:
                check_conn.close()
        except sqlite3.Error as e:
            raise DatabaseException(f"Backup inválido ou corrompido: {e}")

        db_path = DATABASE_DIR / DATABASE_NAME

        # Close the live connection before replacing the file so nothing
        # else is writing to it during the restore.
        self.close()

        try:
            source_conn = sqlite3.connect(str(backup_path))
            dest_conn = sqlite3.connect(str(db_path))
            try:
                source_conn.backup(dest_conn)
            finally:
                source_conn.close()
                dest_conn.close()
        except sqlite3.Error as e:
            raise DatabaseException(f"Erro ao restaurar banco de dados: {e}")
        finally:
            # Reconnect regardless of outcome so the app can keep running.
            self._initialize_connection()
