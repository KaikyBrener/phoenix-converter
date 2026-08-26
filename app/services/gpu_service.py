"""GPU detection and management service"""

from typing import Dict, Optional, List
import subprocess
import platform

from app.utils.system_utils import (
    get_gpu_info as system_get_gpu_info,
    check_ffmpeg_available,
)
from app.utils.exceptions import GPUException
from .logging_service import LoggingService


class GPUService:
    """Service for GPU detection and management"""
    
    _instance: Optional['GPUService'] = None
    _gpu_info: Optional[Dict] = None
    _logger = LoggingService.get_logger()
    
    def __new__(cls) -> 'GPUService':
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        """Initialize GPU service"""
        if self._gpu_info is None:
            self._detect_gpus()
    
    def _detect_gpus(self) -> None:
        """Detect available GPUs"""
        try:
            self._gpu_info = system_get_gpu_info()
            self._logger.info(f"GPU Detection: {self._gpu_info}")
        except Exception as e:
            self._logger.error(f"Error detecting GPUs: {e}")
            self._gpu_info = {
                'available': False,
                'devices': [],
                'primary_gpu': None,
                'error': str(e),
            }
    
    def is_gpu_available(self) -> bool:
        """Check if any GPU is available"""
        return self._gpu_info.get('available', False)
    
    def get_primary_gpu(self) -> Optional[str]:
        """Get primary GPU type"""
        return self._gpu_info.get('primary_gpu')
    
    def get_gpu_devices(self, gpu_type: str = None) -> List[str]:
        """Get GPU devices"""
        if gpu_type:
            return self._gpu_info.get(gpu_type, {}).get('devices', [])
        return self._gpu_info.get('devices', [])
    
    def get_nvidia_acceleration_params(self) -> Dict[str, str]:
        """Get FFmpeg parameters for NVIDIA acceleration"""
        return {
            'vcodec': 'hevc_nvenc',  # or h264_nvenc
            'acodec': 'aac',
        }
    
    def get_intel_acceleration_params(self) -> Dict[str, str]:
        """Get FFmpeg parameters for Intel acceleration"""
        return {
            'vcodec': 'hevc_qsv',  # or h264_qsv
            'acodec': 'aac',
        }
    
    def get_amd_acceleration_params(self) -> Dict[str, str]:
        """Get FFmpeg parameters for AMD acceleration"""
        return {
            'vcodec': 'hevc_amf',  # or h264_amf
            'acodec': 'aac',
        }
    
    def get_gpu_acceleration_params(self) -> Dict[str, str]:
        """Get GPU acceleration parameters based on primary GPU"""
        primary_gpu = self.get_primary_gpu()
        
        if primary_gpu == 'nvidia':
            return self.get_nvidia_acceleration_params()
        elif primary_gpu == 'intel':
            return self.get_intel_acceleration_params()
        elif primary_gpu == 'amd':
            return self.get_amd_acceleration_params()
        
        return {}
    
    def get_full_gpu_info(self) -> Dict:
        """Get full GPU information"""
        return self._gpu_info
