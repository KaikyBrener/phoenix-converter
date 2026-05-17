"""FFmpeg wrapper service for media conversion"""

import subprocess
import json
from pathlib import Path
from typing import Optional, Callable, Dict, Tuple
import re

from app.utils.exceptions import (
    FFmpegException,
    FileValidationException,
    TimeoutException,
)
from app.utils.constants import (
    FFMPEG_EXECUTABLE,
    FFMPEG_PROBE_EXECUTABLE,
    FFMPEG_LOG_LEVEL,
    FFMPEG_TIMEOUT,
    FFMPEG_BUFFER_SIZE,
)
from .logging_service import LoggingService


class FFmpegService:
    """Service for FFmpeg operations"""
    
    _instance: Optional['FFmpegService'] = None
    _logger = LoggingService.get_logger()
    
    def __new__(cls) -> 'FFmpegService':
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        """Initialize FFmpeg service"""
        self._verify_ffmpeg()
        self._verify_ffprobe()
    
    def _verify_ffmpeg(self) -> None:
        """Verify FFmpeg is available"""
        try:
            result = subprocess.run(
                [FFMPEG_EXECUTABLE, '-version'],
                capture_output=True,
                timeout=5,
            )
            if result.returncode != 0:
                raise FFmpegException("FFmpeg não respondeu corretamente")
            self._logger.info("FFmpeg verificado com sucesso")
        except FileNotFoundError:
            raise FFmpegException(
                "FFmpeg não encontrado. Instale FFmpeg e adicione ao PATH."
            )
        except subprocess.TimeoutExpired:
            raise TimeoutException("FFmpeg não respondeu a tempo", 5.0)
    
    def _verify_ffprobe(self) -> None:
        """Verify FFprobe is available"""
        try:
            result = subprocess.run(
                [FFMPEG_PROBE_EXECUTABLE, '-version'],
                capture_output=True,
                timeout=5,
            )
            if result.returncode != 0:
                self._logger.warning("FFprobe não está disponível")
        except FileNotFoundError:
            self._logger.warning("FFprobe não encontrado no PATH")
    
    def get_media_info(self, filepath: str) -> Dict:
        """Get media file information"""
        if not Path(filepath).exists():
            raise FileValidationException(f"Arquivo não encontrado: {filepath}")
        
        try:
            result = subprocess.run(
                [
                    FFMPEG_PROBE_EXECUTABLE,
                    '-v', 'error',
                    '-show_format',
                    '-show_streams',
                    '-of', 'json',
                    filepath,
                ],
                capture_output=True,
                text=True,
                timeout=10,
            )
            
            if result.returncode != 0:
                raise FFmpegException(
                    f"Erro ao obter informações: {result.stderr}",
                    result.returncode
                )
            
            return json.loads(result.stdout)
        
        except json.JSONDecodeError:
            raise FFmpegException("Erro ao decodificar saída do FFprobe")
        except subprocess.TimeoutExpired:
            raise TimeoutException("FFprobe demorou demais", 10.0)
    
    def get_duration(self, filepath: str) -> Optional[float]:
        """Get media duration in seconds"""
        try:
            info = self.get_media_info(filepath)
            if 'format' in info and 'duration' in info['format']:
                return float(info['format']['duration'])
            return None
        except Exception as e:
            self._logger.error(f"Erro ao obter duração: {e}")
            return None
    
    def _run_ffmpeg_with_progress(
        self,
        cmd: list,
        duration: Optional[float],
        progress_callback: Optional[Callable[[float], None]] = None,
    ) -> Tuple[bool, str]:
        """Run FFmpeg command and capture progress"""
        process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            universal_newlines=True,
            bufsize=FFMPEG_BUFFER_SIZE,
        )
        
        time_pattern = re.compile(r"time=(\d+):(\d+):(\d+\.\d+)")
        stderr_lines = []
        last_progress = 0.0
        
        try:
            while True:
                line = process.stderr.readline()
                if line == '' and process.poll() is not None:
                    break
                if line:
                    stderr_lines.append(line)
                    match = time_pattern.search(line)
                    if match and duration and progress_callback:
                        hours, minutes, seconds = match.groups()
                        elapsed = (int(hours) * 3600) + (int(minutes) * 60) + float(seconds)
                        progress = min(100.0, (elapsed / duration) * 100.0)
                        if progress >= last_progress:
                            progress_callback(progress)
                            last_progress = progress
            
            returncode = process.wait(timeout=FFMPEG_TIMEOUT)
            if returncode != 0:
                return False, "".join(stderr_lines[-20:]).strip()
            
            if progress_callback:
                progress_callback(100.0)
            
            return True, "Conversão concluída com sucesso"
        
        except subprocess.TimeoutExpired:
            process.kill()
            return False, "Conversão expirou por timeout"
    
    def convert(
        self,
        input_path: str,
        output_path: str,
        codec_video: str = 'h264',
        codec_audio: str = 'aac',
        bitrate_video: str = '5000k',
        bitrate_audio: str = '192k',
        fps: int = 30,
        resolution: Optional[str] = None,
        progress_callback: Optional[Callable[[float], None]] = None,
        gpu_acceleration: Optional[Dict] = None,
        **kwargs
    ) -> Tuple[bool, str]:
        """Convert media file"""
        if not Path(input_path).exists():
            raise FileValidationException(f"Arquivo de entrada não encontrado: {input_path}")
        
        output_path_obj = Path(output_path)
        output_path_obj.parent.mkdir(parents=True, exist_ok=True)
        
        try:
            duration = self.get_duration(input_path)
            
            # Build FFmpeg command
            cmd = [FFMPEG_EXECUTABLE, '-loglevel', FFMPEG_LOG_LEVEL, '-y', '-i', input_path]
            
            # Add video codec
            cmd.extend(['-vcodec', gpu_acceleration.get('vcodec', codec_video) if gpu_acceleration else codec_video])
            cmd.extend(['-b:v', bitrate_video])
            cmd.extend(['-r', str(fps)])
            
            # Add resolution if specified
            if resolution and resolution != 'original':
                cmd.extend(['-s', resolution])
            
            # Add audio codec
            cmd.extend(['-acodec', gpu_acceleration.get('acodec', codec_audio) if gpu_acceleration else codec_audio])
            cmd.extend(['-b:a', bitrate_audio])
            
            cmd.append(str(output_path_obj))
            
            success, message = self._run_ffmpeg_with_progress(
                cmd,
                duration,
                progress_callback,
            )
            
            # Fallback for .dav if needed
            if not success and input_path.lower().endswith('.dav'):
                self._logger.warning("Falha na conversão DAV, tentando fallback re-encode")
                fallback_cmd = [
                    FFMPEG_EXECUTABLE, '-loglevel', FFMPEG_LOG_LEVEL, '-y',
                    '-fflags', '+genpts', '-i', input_path,
                    '-map', '0:v:0', '-map', '0:a?',
                    '-c:v', 'libx264', '-preset', 'medium',
                    '-c:a', 'aac', '-b:a', bitrate_audio,
                    '-r', str(fps),
                    '-max_muxing_queue_size', '1024',
                    str(output_path_obj),
                ]
                success, message = self._run_ffmpeg_with_progress(
                    fallback_cmd,
                    duration,
                    progress_callback,
                )
            
            if success:
                if not output_path_obj.exists() or output_path_obj.stat().st_size == 0:
                    return False, "Arquivo de saída não foi criado"
            
            return success, message
        
        except Exception as e:
            self._logger.error(f"Erro na conversão: {e}")
            return False, f"Erro: {str(e)}"
