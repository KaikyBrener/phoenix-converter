"""Repository for application settings"""

from typing import Optional
import sqlite3

from app.models.settings_model import Settings, ConversionPreset
from app.utils.exceptions import DatabaseException


class SettingsRepository:
    """Repository for managing application settings"""
    
    def __init__(self, db_connection: sqlite3.Connection):
        """Initialize repository"""
        self.db = db_connection
        self._create_tables()
    
    def _create_tables(self) -> None:
        """Create settings and presets tables"""
        try:
            cursor = self.db.cursor()
            
            # Settings table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS settings (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    max_concurrent_conversions INTEGER,
                    auto_cleanup BOOLEAN,
                    gpu_enabled BOOLEAN,
                    preserve_metadata BOOLEAN,
                    default_output_format TEXT,
                    default_video_codec TEXT,
                    default_audio_codec TEXT,
                    default_quality TEXT,
                    log_level TEXT,
                    theme TEXT,
                    language TEXT,
                    window_width INTEGER,
                    window_height INTEGER,
                    sidebar_visible BOOLEAN,
                    check_updates BOOLEAN
                )
            """)
            
            # Presets table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS presets (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL UNIQUE,
                    video_codec TEXT,
                    audio_codec TEXT,
                    bitrate_video TEXT,
                    bitrate_audio TEXT,
                    fps INTEGER,
                    resolution TEXT,
                    description TEXT,
                    is_custom BOOLEAN
                )
            """)
            
            self.db.commit()
        except sqlite3.Error as e:
            raise DatabaseException(f"Erro ao criar tabelas: {e}")
    
    def get_settings(self) -> Settings:
        """Get application settings"""
        try:
            cursor = self.db.cursor()
            cursor.execute("SELECT * FROM settings LIMIT 1")
            row = cursor.fetchone()
            
            if row:
                return self._row_to_settings(row)
            else:
                # Return default settings
                return Settings()
        except sqlite3.Error as e:
            raise DatabaseException(f"Erro ao buscar configurações: {e}")
    
    def save_settings(self, settings: Settings) -> None:
        """Save application settings"""
        try:
            cursor = self.db.cursor()
            
            # Check if settings exist
            cursor.execute("SELECT id FROM settings LIMIT 1")
            existing = cursor.fetchone()
            
            if existing:
                # Update
                cursor.execute("""
                    UPDATE settings SET
                        max_concurrent_conversions = ?,
                        auto_cleanup = ?,
                        gpu_enabled = ?,
                        preserve_metadata = ?,
                        default_output_format = ?,
                        default_video_codec = ?,
                        default_audio_codec = ?,
                        default_quality = ?,
                        log_level = ?,
                        theme = ?,
                        language = ?,
                        window_width = ?,
                        window_height = ?,
                        sidebar_visible = ?,
                        check_updates = ?
                    WHERE id = 1
                """, (
                    settings.max_concurrent_conversions,
                    settings.auto_cleanup,
                    settings.gpu_enabled,
                    settings.preserve_metadata,
                    settings.default_output_format,
                    settings.default_video_codec,
                    settings.default_audio_codec,
                    settings.default_quality,
                    settings.log_level,
                    settings.theme,
                    settings.language,
                    settings.window_width,
                    settings.window_height,
                    settings.sidebar_visible,
                    settings.check_updates
                ))
            else:
                # Insert
                cursor.execute("""
                    INSERT INTO settings (
                        max_concurrent_conversions, auto_cleanup, gpu_enabled,
                        preserve_metadata, default_output_format, default_video_codec,
                        default_audio_codec, default_quality, log_level, theme,
                        language, window_width, window_height, sidebar_visible,
                        check_updates
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    settings.max_concurrent_conversions,
                    settings.auto_cleanup,
                    settings.gpu_enabled,
                    settings.preserve_metadata,
                    settings.default_output_format,
                    settings.default_video_codec,
                    settings.default_audio_codec,
                    settings.default_quality,
                    settings.log_level,
                    settings.theme,
                    settings.language,
                    settings.window_width,
                    settings.window_height,
                    settings.sidebar_visible,
                    settings.check_updates
                ))
            
            self.db.commit()
        except sqlite3.Error as e:
            raise DatabaseException(f"Erro ao salvar configurações: {e}")
    
    def get_preset(self, name: str) -> Optional[ConversionPreset]:
        """Get conversion preset by name"""
        try:
            cursor = self.db.cursor()
            cursor.execute("SELECT * FROM presets WHERE name = ?", (name,))
            row = cursor.fetchone()
            return self._row_to_preset(row) if row else None
        except sqlite3.Error as e:
            raise DatabaseException(f"Erro ao buscar preset: {e}")
    
    def get_all_presets(self) -> list:
        """Get all conversion presets"""
        try:
            cursor = self.db.cursor()
            cursor.execute("SELECT * FROM presets")
            rows = cursor.fetchall()
            return [self._row_to_preset(row) for row in rows if row]
        except sqlite3.Error as e:
            raise DatabaseException(f"Erro ao buscar presets: {e}")
    
    def save_preset(self, preset: ConversionPreset) -> None:
        """Save conversion preset"""
        try:
            cursor = self.db.cursor()
            cursor.execute("""
                INSERT OR REPLACE INTO presets (
                    name, video_codec, audio_codec, bitrate_video, bitrate_audio,
                    fps, resolution, description, is_custom
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                preset.name, preset.video_codec, preset.audio_codec,
                preset.bitrate_video, preset.bitrate_audio, preset.fps,
                preset.resolution, preset.description, preset.is_custom
            ))
            self.db.commit()
        except sqlite3.Error as e:
            raise DatabaseException(f"Erro ao salvar preset: {e}")
    
    def _row_to_settings(self, row: tuple) -> Settings:
        """Convert database row to Settings object"""
        return Settings(
            id=row[0],
            max_concurrent_conversions=row[1],
            auto_cleanup=bool(row[2]),
            gpu_enabled=bool(row[3]),
            preserve_metadata=bool(row[4]),
            default_output_format=row[5],
            default_video_codec=row[6],
            default_audio_codec=row[7],
            default_quality=row[8],
            log_level=row[9],
            theme=row[10],
            language=row[11],
            window_width=row[12],
            window_height=row[13],
            sidebar_visible=bool(row[14]),
            check_updates=bool(row[15])
        )
    
    def _row_to_preset(self, row: tuple) -> ConversionPreset:
        """Convert database row to ConversionPreset object"""
        return ConversionPreset(
            id=row[0],
            name=row[1],
            video_codec=row[2],
            audio_codec=row[3],
            bitrate_video=row[4],
            bitrate_audio=row[5],
            fps=row[6],
            resolution=row[7],
            description=row[8],
            is_custom=bool(row[9])
        )
