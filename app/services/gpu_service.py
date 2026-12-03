"""GPU detection and management service"""

from typing import Dict, Optional, List
import subprocess
import platform
import threading

from app.utils.system_utils import (
    get_gpu_info as system_get_gpu_info,
    check_ffmpeg_available,
)
from app.utils.constants import FFMPEG_EXECUTABLE
from app.utils.exceptions import GPUException
from app.utils.process_utils import subprocess_kwargs
from .logging_service import LoggingService


class GPUService:
    """Service for GPU detection and management"""
    
    _instance: Optional['GPUService'] = None
    _gpu_info: Optional[Dict] = None
    _logger = LoggingService.get_logger()
    _probe_cache: Dict[str, bool] = {}
    _probe_lock = threading.Lock()
    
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
    
    # Hardware encoder name suffix by vendor: h264_nvenc, h264_qsv, h264_amf (and hevc_*)
    ENCODER_SUFFIX = {'nvidia': 'nvenc', 'intel': 'qsv', 'amd': 'amf'}

    @staticmethod
    def _normalize_codec(codec: str) -> str:
        return 'hevc' if str(codec).lower() in ('hevc', 'h265', 'libx265') else 'h264'

    def _vendor_order(self) -> List[str]:
        """Detected vendors first (primary first), then the others as a safety net"""
        detected = [v for v in ('nvidia', 'amd', 'intel') if self._gpu_info.get(v, {}).get('available')]
        primary = self.get_primary_gpu()
        if primary in detected:
            detected.remove(primary)
            detected.insert(0, primary)
        return detected + [v for v in self.ENCODER_SUFFIX if v not in detected]

    @classmethod
    def encoder_works(cls, encoder: str) -> bool:
        """Test-encode a few frames with ``encoder``: the only reliable way to know that the
        bundled FFmpeg, the driver and the card all support it. Cached per encoder."""
        with cls._probe_lock:
            if encoder not in cls._probe_cache:
                cls._probe_cache[encoder] = cls._probe_encoder(encoder)
            return cls._probe_cache[encoder]

    @staticmethod
    def _probe_encoder(encoder: str) -> bool:
        try:
            result = subprocess.run(
                [FFMPEG_EXECUTABLE, '-hide_banner', '-loglevel', 'error',
                 '-f', 'lavfi', '-i', 'color=c=black:s=256x256:d=0.2:r=10',
                 '-frames:v', '2', '-c:v', encoder, '-f', 'null', '-'],
                capture_output=True, timeout=20, **subprocess_kwargs(),
            )
            return result.returncode == 0
        except Exception:
            return False

    def get_gpu_acceleration_params(self, codec: str = 'h264') -> Dict[str, str]:
        """Parameters of the first hardware encoder that really works for ``codec``.

        Empty when none works: the caller then encodes on the CPU.
        """
        codec = self._normalize_codec(codec)
        for vendor in self._vendor_order():
            encoder = f"{codec}_{self.ENCODER_SUFFIX[vendor]}"
            if self.encoder_works(encoder):
                self._logger.info(f"Encoder de GPU em uso: {encoder}")
                return {'vcodec': encoder, 'acodec': 'aac'}
        self._logger.info(f"Nenhum encoder de GPU funcional para {codec}; usando CPU")
        return {}

    def get_full_gpu_info(self) -> Dict:
        """Get full GPU information"""
        return self._gpu_info
