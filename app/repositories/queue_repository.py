"""Repository for queue data persistence"""

from typing import Optional, List
from datetime import datetime
import sqlite3

from app.models.queue_model import QueueItem
from app.utils.exceptions import DatabaseException


class QueueRepository:
    """Repository for managing queue data"""
    
    def __init__(self, db_connection: sqlite3.Connection):
        """Initialize repository"""
        self.db = db_connection
        self._create_table()
    
    def _create_table(self) -> None:
        """Create queue table"""
        try:
            cursor = self.db.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS queue (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    task_id TEXT NOT NULL UNIQUE,
                    input_path TEXT NOT NULL,
                    output_path TEXT NOT NULL,
                    output_format TEXT NOT NULL,
                    state TEXT,
                    priority INTEGER,
                    retry_count INTEGER,
                    max_retries INTEGER,
                    error_message TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    started_at TIMESTAMP,
                    completed_at TIMESTAMP
                )
            """)
            self.db.commit()
        except sqlite3.Error as e:
            raise DatabaseException(f"Erro ao criar tabela: {e}")
    
    def insert(self, queue_item: QueueItem) -> int:
        """Insert queue item"""
        try:
            cursor = self.db.cursor()
            cursor.execute("""
                INSERT INTO queue (
                    task_id, input_path, output_path, output_format, state,
                    priority, retry_count, max_retries, error_message,
                    created_at, updated_at, started_at, completed_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                queue_item.task_id, queue_item.input_path, queue_item.output_path,
                queue_item.output_format, queue_item.state, queue_item.priority,
                queue_item.retry_count, queue_item.max_retries,
                queue_item.error_message, queue_item.created_at,
                queue_item.updated_at, queue_item.started_at,
                queue_item.completed_at
            ))
            self.db.commit()
            return cursor.lastrowid
        except sqlite3.Error as e:
            raise DatabaseException(f"Erro ao inserir item: {e}")
    
    def get_all(self) -> List[QueueItem]:
        """Get all queue items"""
        try:
            cursor = self.db.cursor()
            cursor.execute("SELECT * FROM queue ORDER BY priority, created_at")
            rows = cursor.fetchall()
            return [self._row_to_queue_item(row) for row in rows if row]
        except sqlite3.Error as e:
            raise DatabaseException(f"Erro ao buscar itens: {e}")
    
    def update_state(self, task_id: str, state: str) -> None:
        """Update queue item state"""
        try:
            cursor = self.db.cursor()
            cursor.execute(
                "UPDATE queue SET state = ?, updated_at = ? WHERE task_id = ?",
                (state, datetime.now(), task_id)
            )
            self.db.commit()
        except sqlite3.Error as e:
            raise DatabaseException(f"Erro ao atualizar estado: {e}")
    
    def delete(self, task_id: str) -> None:
        """Delete queue item"""
        try:
            cursor = self.db.cursor()
            cursor.execute("DELETE FROM queue WHERE task_id = ?", (task_id,))
            self.db.commit()
        except sqlite3.Error as e:
            raise DatabaseException(f"Erro ao deletar item: {e}")
    
    def _row_to_queue_item(self, row: tuple) -> QueueItem:
        """Convert database row to QueueItem object"""
        return QueueItem(
            id=row[0],
            task_id=row[1],
            input_path=row[2],
            output_path=row[3],
            output_format=row[4],
            state=row[5],
            priority=row[6],
            retry_count=row[7],
            max_retries=row[8],
            error_message=row[9],
            created_at=row[10],
            updated_at=row[11],
            started_at=row[12],
            completed_at=row[13]
        )
