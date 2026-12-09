"""Database migrations"""

import sqlite3
from typing import Optional

from app.utils.exceptions import DatabaseException


def run_migrations(connection: sqlite3.Connection) -> None:
    """Apply the pending migrations, each one atomically, in order.

    A migration and its row in ``migrations`` are committed together: if it fails, it is rolled
    back and the database stays as it was (DDL is transactional in SQLite). A database that has
    migrations this version does not know was written by a newer PHOENIX Converter: it is
    refused instead of being used with a schema the code does not understand.
    """
    try:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS migrations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT UNIQUE NOT NULL,
                applied_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        connection.commit()
        applied = {row[0] for row in connection.execute("SELECT name FROM migrations")}
    except sqlite3.Error as e:
        raise DatabaseException(f"Erro ao executar migrações: {e}")

    known = {name for name, _ in MIGRATIONS}
    unknown = sorted(applied - known)
    if unknown:
        raise DatabaseException(
            "O banco de dados foi criado por uma versão mais nova do PHOENIX Converter "
            f"(migrações desconhecidas: {', '.join(unknown)}). Atualize o aplicativo ou "
            "restaure um backup."
        )

    for name, migration in MIGRATIONS:
        if name in applied:
            continue
        try:
            connection.execute("BEGIN")
            migration(connection)
            connection.execute("INSERT INTO migrations (name) VALUES (?)", (name,))
            connection.commit()
        except Exception as e:
            connection.rollback()
            raise DatabaseException(f"Erro ao aplicar a migração {name}: {e}")


def pending_migrations(connection: sqlite3.Connection) -> list:
    """Names of the migrations not applied to this database yet"""
    try:
        applied = {row[0] for row in connection.execute("SELECT name FROM migrations")}
    except sqlite3.Error:  # no migrations table: a new database
        applied = set()
    return [name for name, _ in MIGRATIONS if name not in applied]


def create_conversions_table(connection: sqlite3.Connection) -> None:
    """Create conversions table"""
    cursor = connection.cursor()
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
            progress REAL DEFAULT 0.0,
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


def create_settings_table(connection: sqlite3.Connection) -> None:
    """Create settings table"""
    cursor = connection.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS settings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            max_concurrent_conversions INTEGER DEFAULT 2,
            auto_cleanup BOOLEAN DEFAULT 1,
            gpu_enabled BOOLEAN DEFAULT 1,
            preserve_metadata BOOLEAN DEFAULT 1,
            default_output_format TEXT DEFAULT 'mp4',
            default_video_codec TEXT DEFAULT 'h264',
            default_audio_codec TEXT DEFAULT 'aac',
            default_quality TEXT DEFAULT 'medium',
            log_level TEXT DEFAULT 'INFO',
            theme TEXT DEFAULT 'dark',
            language TEXT DEFAULT 'pt-BR',
            window_width INTEGER DEFAULT 1400,
            window_height INTEGER DEFAULT 900,
            sidebar_visible BOOLEAN DEFAULT 1,
            check_updates BOOLEAN DEFAULT 1
        )
    """)


def create_queue_table(connection: sqlite3.Connection) -> None:
    """Create queue table"""
    cursor = connection.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS queue (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            task_id TEXT NOT NULL UNIQUE,
            input_path TEXT NOT NULL,
            output_path TEXT NOT NULL,
            output_format TEXT NOT NULL,
            state TEXT DEFAULT 'queued',
            priority INTEGER DEFAULT 0,
            retry_count INTEGER DEFAULT 0,
            max_retries INTEGER DEFAULT 3,
            error_message TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            started_at TIMESTAMP,
            completed_at TIMESTAMP
        )
    """)


def create_presets_table(connection: sqlite3.Connection) -> None:
    """Create presets table"""
    cursor = connection.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS presets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            video_codec TEXT DEFAULT 'h264',
            audio_codec TEXT DEFAULT 'aac',
            bitrate_video TEXT DEFAULT '5000k',
            bitrate_audio TEXT DEFAULT '192k',
            fps INTEGER DEFAULT 30,
            resolution TEXT DEFAULT 'original',
            description TEXT,
            is_custom BOOLEAN DEFAULT 1
        )
    """)
    
    # Insert default presets
    cursor.execute("""
        INSERT OR IGNORE INTO presets (name, video_codec, audio_codec, bitrate_video, bitrate_audio, fps, resolution, description, is_custom)
        VALUES ('YouTube', 'h264', 'aac', '8000k', '256k', 30, '1920x1080', 'Otimizado para YouTube', 0)
    """)
    cursor.execute("""
        INSERT OR IGNORE INTO presets (name, video_codec, audio_codec, bitrate_video, bitrate_audio, fps, resolution, description, is_custom)
        VALUES ('Instagram', 'h264', 'aac', '5000k', '128k', 30, '1080x1350', 'Otimizado para Instagram', 0)
    """)
    cursor.execute("""
        INSERT OR IGNORE INTO presets (name, video_codec, audio_codec, bitrate_video, bitrate_audio, fps, resolution, description, is_custom)
        VALUES ('Portátil', 'h264', 'aac', '2500k', '128k', 24, '1280x720', 'Para dispositivos móveis', 0)
    """)
    cursor.execute("""
        INSERT OR IGNORE INTO presets (name, video_codec, audio_codec, bitrate_video, bitrate_audio, fps, resolution, description, is_custom)
        VALUES ('Alta Qualidade', 'h265', 'aac', '15000k', '320k', 60, '3840x2160', 'Máxima qualidade', 0)
    """)
    


def create_favorites_table(connection: sqlite3.Connection) -> None:
    """Create favorites table"""
    cursor = connection.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS favorites (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            conversion_id INTEGER NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (conversion_id) REFERENCES conversions(id)
        )
    """)


# Applied in this order and never renamed or removed. To change the schema, append a new
# function (e.g. '006_add_x' doing ALTER TABLE) and a test that upgrades an old database.
MIGRATIONS = [
    ('001_create_conversions', create_conversions_table),
    ('002_create_settings', create_settings_table),
    ('003_create_queue', create_queue_table),
    ('004_create_presets', create_presets_table),
    ('005_create_favorites', create_favorites_table),
]
