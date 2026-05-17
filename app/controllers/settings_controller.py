"""Controller for settings operations"""

from typing import Dict, Optional

from app.models.settings_model import Settings, ConversionPreset
from app.repositories.settings_repository import SettingsRepository
from app.database.database_manager import DatabaseManager
from app.services.logging_service import LoggingService


class SettingsController:
    """Controller for settings operations"""
    
    def __init__(self):
        """Initialize settings controller"""
        self._db_manager = DatabaseManager()
        self._settings_repo = SettingsRepository(self._db_manager.get_connection())
        self._logger = LoggingService.get_logger()
    
    def get_settings(self) -> Settings:
        """Get application settings"""
        try:
            return self._settings_repo.get_settings()
        except Exception as e:
            self._logger.error(f"Error getting settings: {e}")
            return Settings()
    
    def save_settings(self, settings: Settings) -> bool:
        """Save application settings"""
        try:
            self._settings_repo.save_settings(settings)
            self._logger.info("Settings saved successfully")
            return True
        except Exception as e:
            self._logger.error(f"Error saving settings: {e}")
            return False
    
    def update_setting(self, key: str, value: any) -> bool:
        """Update single setting"""
        try:
            settings = self.get_settings()
            setattr(settings, key, value)
            return self.save_settings(settings)
        except Exception as e:
            self._logger.error(f"Error updating setting: {e}")
            return False
    
    def get_preset(self, name: str) -> Optional[ConversionPreset]:
        """Get conversion preset"""
        try:
            return self._settings_repo.get_preset(name)
        except Exception as e:
            self._logger.error(f"Error getting preset: {e}")
            return None
    
    def get_all_presets(self) -> list:
        """Get all conversion presets"""
        try:
            return self._settings_repo.get_all_presets()
        except Exception as e:
            self._logger.error(f"Error getting presets: {e}")
            return []
    
    def save_preset(self, preset: ConversionPreset) -> bool:
        """Save conversion preset"""
        try:
            self._settings_repo.save_preset(preset)
            self._logger.info(f"Preset saved: {preset.name}")
            return True
        except Exception as e:
            self._logger.error(f"Error saving preset: {e}")
            return False
