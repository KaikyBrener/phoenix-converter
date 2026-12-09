"""Database connection and management"""

import sqlite3
from pathlib import Path
from typing import Optional

from loguru import logger

from app.utils.constants import (
    DATABASE_NAME,
    DATABASE_DIR,
    DATABASE_BACKUP_DIR,
    DATABASE_BACKUPS_KEPT,
    DATABASE_TIMEOUT,
    DATABASE_CHECK_SAME_THREAD,
    DATABASE_JOURNAL_MODE,
)
from app.utils.exceptions import DatabaseException
from .backup import startup_backup
from .migrations import run_migrations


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
            )
            
            # Enable WAL mode for better concurrency
            self._connection.execute(f'PRAGMA journal_mode={DATABASE_JOURNAL_MODE}')
            self._connection.execute('PRAGMA synchronous=NORMAL')
            self._connection.execute('PRAGMA cache_size=10000')
            
            # Restore point before anything (migrations included) changes the file
            try:
                startup_backup(self._connection, DATABASE_BACKUP_DIR, DATABASE_BACKUPS_KEPT)
            except Exception as e:
                logger.warning(f"Não foi possível fazer o backup do banco de dados: {e}")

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
