"""Conversion data models"""

from dataclasses import dataclass, field, asdict
from datetime import datetime
from typing import Optional, Dict, Any
from enum import Enum
import json

from app.utils.constants import ConversionState


@dataclass
class ConversionTask:
    """Data class for conversion task"""
    
    input_path: str
    output_path: str
    output_format: str
    video_codec: str = "h264"
    audio_codec: str = "aac"
    bitrate_video: str = "5000k"
    bitrate_audio: str = "192k"
    fps: int = 30
    resolution: str = "original"
    preset: str = "medium"
    task_id: Optional[str] = None
    created_at: Optional[datetime] = field(default_factory=datetime.now)
    gpu_enabled: bool = True
    preserve_metadata: bool = True
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        data = asdict(self)
        data['created_at'] = self.created_at.isoformat() if self.created_at else None
        return data
    
    def to_json(self) -> str:
        """Convert to JSON string"""
        return json.dumps(self.to_dict())


@dataclass
class ConversionHistory:
    """Data class for conversion history record"""
    
    id: Optional[int] = None
    input_path: str = ""
    output_path: str = ""
    output_format: str = ""
    video_codec: str = "h264"
    audio_codec: str = "aac"
    bitrate_video: str = "5000k"
    bitrate_audio: str = "192k"
    fps: int = 30
    resolution: str = "original"
    state: str = ConversionState.PENDING.value
    progress: float = 0.0
    duration_seconds: Optional[float] = None
    file_size_input: Optional[int] = None
    file_size_output: Optional[int] = None
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    error_message: Optional[str] = None
    created_at: Optional[datetime] = field(default_factory=datetime.now)
    updated_at: Optional[datetime] = field(default_factory=datetime.now)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        data = asdict(self)
        data['created_at'] = self.created_at.isoformat() if self.created_at else None
        data['updated_at'] = self.updated_at.isoformat() if self.updated_at else None
        data['start_time'] = self.start_time.isoformat() if self.start_time else None
        data['end_time'] = self.end_time.isoformat() if self.end_time else None
        return data
    
    def to_json(self) -> str:
        """Convert to JSON string"""
        return json.dumps(self.to_dict())
