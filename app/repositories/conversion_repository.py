"""Repository for conversion history data"""

from typing import Optional, List
from datetime import datetime
import sqlite3

from app.models.conversion_model import ConversionHistory
from app.utils.exceptions import DatabaseException


def _parse_timestamp(value) -> Optional[datetime]:
    """SQLite returns timestamps as text ("2026-12-10 14:53:14[.ffffff]"); the model wants datetime."""
    if value is None or isinstance(value, datetime):
        return value
    try:
        return datetime.fromisoformat(str(value))
    except ValueError:
        return None


class ConversionRepository:
    """Repository for managing conversion history"""
    
    def __init__(self, db_connection: sqlite3.Connection):
        """Initialize repository"""
        self.db = db_connection
        self._create_table()
    
    def _create_table(self) -> None:
        """Create conversions table if not exists"""
        try:
            cursor = self.db.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS conversions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    input_path TEXT NOT NULL,
                    output_path TEXT NOT NULL,
                    output_format TEXT NOT NULL,
                    video_codec TEXT,
                    audio_codec TEXT,
                    bitrate_video TEXT,
                    bitrate_audio TEXT,
                    fps INTEGER,
                    resolution TEXT,
                    state TEXT,
                    progress REAL,
                    duration_seconds REAL,
                    file_size_input INTEGER,
                    file_size_output INTEGER,
                    start_time TIMESTAMP,
                    end_time TIMESTAMP,
                    error_message TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            self.db.commit()
        except sqlite3.Error as e:
            raise DatabaseException(f"Erro ao criar tabela: {e}")
    
    def insert(self, history: ConversionHistory) -> int:
        """Insert conversion history record"""
        try:
            cursor = self.db.cursor()
            cursor.execute("""
                INSERT INTO conversions (
                    input_path, output_path, output_format, video_codec, audio_codec,
                    bitrate_video, bitrate_audio, fps, resolution, state, progress,
                    duration_seconds, file_size_input, file_size_output, start_time,
                    end_time, error_message, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                history.input_path, history.output_path, history.output_format,
                history.video_codec, history.audio_codec, history.bitrate_video,
                history.bitrate_audio, history.fps, history.resolution,
                history.state, history.progress, history.duration_seconds,
                history.file_size_input, history.file_size_output,
                history.start_time, history.end_time, history.error_message,
                history.created_at, history.updated_at
            ))
            self.db.commit()
            return cursor.lastrowid
        except sqlite3.Error as e:
            raise DatabaseException(f"Erro ao inserir registro: {e}")
    
    def update(self, history: ConversionHistory) -> None:
        """Update conversion history record"""
        try:
            history.updated_at = datetime.now()
            cursor = self.db.cursor()
            cursor.execute("""
                UPDATE conversions SET
                    state = ?, progress = ?, start_time = ?, end_time = ?,
                    error_message = ?, file_size_output = ?, updated_at = ?
                WHERE id = ?
            """, (
                history.state, history.progress, history.start_time, history.end_time,
                history.error_message, history.file_size_output,
                history.updated_at, history.id
            ))
            self.db.commit()
        except sqlite3.Error as e:
            raise DatabaseException(f"Erro ao atualizar registro: {e}")
    
    def get_by_id(self, record_id: int) -> Optional[ConversionHistory]:
        """Get conversion history by ID"""
        try:
            cursor = self.db.cursor()
            cursor.execute("SELECT * FROM conversions WHERE id = ?", (record_id,))
            row = cursor.fetchone()
            return self._row_to_history(row) if row else None
        except sqlite3.Error as e:
            raise DatabaseException(f"Erro ao buscar registro: {e}")
    
    def get_all(self, limit: int = 100, offset: int = 0) -> List[ConversionHistory]:
        """Get all conversion history records"""
        try:
            cursor = self.db.cursor()
            cursor.execute(
                "SELECT * FROM conversions ORDER BY created_at DESC LIMIT ? OFFSET ?",
                (limit, offset)
            )
            rows = cursor.fetchall()
            return [self._row_to_history(row) for row in rows if row]
        except sqlite3.Error as e:
            raise DatabaseException(f"Erro ao buscar registros: {e}")
    
    def get_by_state(self, state: str) -> List[ConversionHistory]:
        """Get conversions by state"""
        try:
            cursor = self.db.cursor()
            cursor.execute("SELECT * FROM conversions WHERE state = ? ORDER BY created_at DESC", (state,))
            rows = cursor.fetchall()
            return [self._row_to_history(row) for row in rows if row]
        except sqlite3.Error as e:
            raise DatabaseException(f"Erro ao buscar registros por estado: {e}")
    
    def _row_to_history(self, row: tuple) -> ConversionHistory:
        """Convert database row to ConversionHistory object"""
        return ConversionHistory(
            id=row[0],
            input_path=row[1],
            output_path=row[2],
            output_format=row[3],
            video_codec=row[4],
            audio_codec=row[5],
            bitrate_video=row[6],
            bitrate_audio=row[7],
            fps=row[8],
            resolution=row[9],
            state=row[10],
            progress=row[11],
            duration_seconds=row[12],
            file_size_input=row[13],
            file_size_output=row[14],
            start_time=_parse_timestamp(row[15]),
            end_time=_parse_timestamp(row[16]),
            error_message=row[17],
            created_at=_parse_timestamp(row[18]),
            updated_at=_parse_timestamp(row[19])
        )
