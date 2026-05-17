"""Settings and preset data models"""

from dataclasses import dataclass, field, asdict
from typing import Optional, Dict, Any
import json


@dataclass
class ConversionPreset:
    """Data class for conversion preset"""
    
    name: str
    video_codec: str = "h264"
    audio_codec: str = "aac"
    bitrate_video: str = "5000k"
    bitrate_audio: str = "192k"
    fps: int = 30
    resolution: str = "original"
    description: str = ""
    is_custom: bool = True
    id: Optional[int] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return asdict(self)
    
    def to_json(self) -> str:
        """Convert to JSON string"""
        return json.dumps(self.to_dict())


@dataclass
class Settings:
    """Data class for application settings"""
    
    max_concurrent_conversions: int = 2
    auto_cleanup: bool = True
    gpu_enabled: bool = True
    preserve_metadata: bool = True
    default_output_format: str = "mp4"
    default_video_codec: str = "h264"
    default_audio_codec: str = "aac"
    default_quality: str = "medium"
    log_level: str = "INFO"
    theme: str = "dark"
    language: str = "pt-BR"
    window_width: int = 1400
    window_height: int = 900
    sidebar_visible: bool = True
    check_updates: bool = True
    id: Optional[int] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return asdict(self)
    
    def to_json(self) -> str:
        """Convert to JSON string"""
        return json.dumps(self.to_dict())
