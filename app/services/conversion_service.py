"""High-level conversion service"""

import os
import uuid
from typing import Optional, Callable, Dict
import threading
from pathlib import Path

from app.models.conversion_model import ConversionTask
from app.utils.constants import ConversionState, MIN_DISK_SPACE_GB
from app.utils.validators import (
    validate_input_file,
    validate_output_path,
    validate_output_format,
    validate_disk_space,
)
from app.utils.exceptions import ConversionException
from .logging_service import LoggingService
from .ffmpeg_service import FFmpegService
from .gpu_service import GPUService


def required_disk_gb(input_path: str) -> float:
    """Free space a conversion asks for: 2 GB, or the input size plus 10 % when bigger"""
    try:
        input_gb = os.path.getsize(input_path) / (1024 ** 3)
    except OSError:
        input_gb = 0.0
    return max(float(MIN_DISK_SPACE_GB), round(input_gb * 1.1, 2))


class ConversionService:
    """High-level conversion service"""
    
    _instance: Optional['ConversionService'] = None
    _logger = LoggingService.get_logger()
    _ffmpeg_service = FFmpegService()
    _gpu_service = GPUService()
    
    def __new__(cls) -> 'ConversionService':
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def _normalize_output_path(self, output_path: str, output_format: str) -> str:
        """Ensure output path has correct extension"""
        path = Path(output_path)
        if path.suffix == "":
            return str(path.with_suffix(f".{output_format}"))
        return output_path
    
    def create_conversion_task(
        self,
        input_path: str,
        output_path: str,
        output_format: str,
        video_codec: str = "h264",
        audio_codec: str = "aac",
        bitrate_video: str = "5000k",
        bitrate_audio: str = "192k",
        fps: int = 30,
        resolution: str = "original",
        preset: str = "medium",
        gpu_enabled: bool = True,
    ) -> ConversionTask:
        """Create conversion task with validation"""
        output_path = self._normalize_output_path(output_path, output_format)
        
        # Validate input file
        is_valid, error = validate_input_file(input_path)
        if not is_valid:
            raise ConversionException(error)
        
        # Validate output path
        is_valid, error = validate_output_path(output_path, allow_overwrite=False)
        if not is_valid:
            raise ConversionException(error)
        
        # Validate output format
        validate_output_format(output_format)
        
        # Check disk space: the 2 GB floor, or more for a big input. A remux writes about as much
        # as it reads; a re-encode that grows the file is caught by FFmpeg ("disco cheio")
        is_valid, error = validate_disk_space(
            str(Path(output_path).parent), required_disk_gb(input_path)
        )
        if not is_valid:
            raise ConversionException(error)
        
        # Create task
        task = ConversionTask(
            task_id=str(uuid.uuid4()),
            input_path=input_path,
            output_path=output_path,
            output_format=output_format,
            video_codec=video_codec,
            audio_codec=audio_codec,
            bitrate_video=bitrate_video,
            bitrate_audio=bitrate_audio,
            fps=fps,
            resolution=resolution,
            preset=preset,
            gpu_enabled=gpu_enabled,
        )
        
        self._logger.info(f"Task criada: {task.task_id}")
        return task
    
    def start_conversion(
        self,
        task: ConversionTask,
        progress_callback: Optional[Callable[[float], None]] = None,
        cancel_event: Optional['threading.Event'] = None,
        pause_event: Optional['threading.Event'] = None,
    ) -> tuple[bool, str]:
        """Start conversion process"""
        try:
            # Prepare GPU acceleration params if enabled
            gpu_params = None
            if task.gpu_enabled:
                # Which encoder works is decided by test-encoding, not by vendor detection
                gpu_params = self._gpu_service.get_gpu_acceleration_params(task.video_codec) or None
            
            # Start conversion
            success, message = self._ffmpeg_service.convert(
                input_path=task.input_path,
                output_path=task.output_path,
                codec_video=task.video_codec,
                codec_audio=task.audio_codec,
                bitrate_video=task.bitrate_video,
                bitrate_audio=task.bitrate_audio,
                fps=task.fps,
                resolution=task.resolution if task.resolution != 'original' else None,
                progress_callback=progress_callback,
                gpu_acceleration=gpu_params,
                cancel_event=cancel_event,
                pause_event=pause_event,
            )
            
            return success, message
        
        except Exception as e:
            self._logger.error(f"Erro ao iniciar conversão: {e}")
            return False, str(e)
