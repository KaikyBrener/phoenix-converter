"""
System utility functions
"""

import os
import sys
import platform
import psutil
from typing import Dict, Optional, List

from .exceptions import GPUException
from .constants import FFMPEG_EXECUTABLE, FFMPEG_PROBE_EXECUTABLE


def get_system_info() -> Dict[str, any]:
    """
    Get comprehensive system information
    
    Returns:
        Dictionary with system information
    """
    return {
        'platform': platform.system(),
        'platform_release': platform.release(),
        'platform_version': platform.version(),
        'architecture': platform.machine(),
        'processor': platform.processor(),
        'python_version': platform.python_version(),
        'python_implementation': platform.python_implementation(),
        'cpu_count': psutil.cpu_count(logical=False),
        'cpu_count_logical': psutil.cpu_count(logical=True),
        'cpu_percent': psutil.cpu_percent(interval=1),
        'virtual_memory': {
            'total': psutil.virtual_memory().total,
            'available': psutil.virtual_memory().available,
            'percent': psutil.virtual_memory().percent,
            'used': psutil.virtual_memory().used,
        },
        'swap_memory': {
            'total': psutil.swap_memory().total,
            'used': psutil.swap_memory().used,
            'free': psutil.swap_memory().free,
            'percent': psutil.swap_memory().percent,
        },
        'boot_time': psutil.boot_time(),
    }


def get_memory_usage() -> Dict[str, any]:
    """
    Get current memory usage
    
    Returns:
        Dictionary with memory information
    """
    virtual_mem = psutil.virtual_memory()
    swap_mem = psutil.swap_memory()
    
    return {
        'virtual': {
            'total': virtual_mem.total,
            'available': virtual_mem.available,
            'percent': virtual_mem.percent,
            'used': virtual_mem.used,
            'free': virtual_mem.free,
        },
        'swap': {
            'total': swap_mem.total,
            'used': swap_mem.used,
            'free': swap_mem.free,
            'percent': swap_mem.percent,
        }
    }


def get_cpu_usage() -> Dict[str, any]:
    """
    Get CPU usage information
    
    Returns:
        Dictionary with CPU information
    """
    cpu_percent = psutil.cpu_percent(interval=1, percpu=True)
    
    return {
        'total_percent': sum(cpu_percent) / len(cpu_percent),
        'per_core': cpu_percent,
        'core_count': psutil.cpu_count(logical=False),
        'logical_count': psutil.cpu_count(logical=True),
        'freq': psutil.cpu_freq()._asdict() if psutil.cpu_freq() else None,
    }


def get_disk_info(path: str = '/') -> Dict[str, any]:
    """
    Get disk information for a path
    
    Args:
        path: Disk path to check
    
    Returns:
        Dictionary with disk information
    """
    try:
        disk_usage = psutil.disk_usage(path)
        
        return {
            'total': disk_usage.total,
            'used': disk_usage.used,
            'free': disk_usage.free,
            'percent': disk_usage.percent,
            'path': path,
        }
    except Exception as e:
        return {'error': str(e)}


def get_gpu_info() -> Dict[str, any]:
    """
    Get GPU information
    
    Returns:
        Dictionary with GPU information
    """
    gpu_info = {
        'available': False,
        'devices': [],
        'primary_gpu': None,
        'nvidia': {'available': False, 'devices': []},
        'intel': {'available': False, 'devices': []},
        'amd': {'available': False, 'devices': []},
    }
    
    # Check NVIDIA GPU
    try:
        import subprocess
        result = subprocess.run(
            ['nvidia-smi', '--list-gpus'],
            capture_output=True,
            text=True,
            timeout=5
        )
        if result.returncode == 0:
            devices = result.stdout.strip().split('\n')
            gpu_info['nvidia']['available'] = True
            gpu_info['nvidia']['devices'] = devices
            gpu_info['available'] = True
            if devices and not gpu_info['primary_gpu']:
                gpu_info['primary_gpu'] = 'nvidia'
    except Exception:
        pass
    
    # Check Intel/AMD GPU (Windows) via CIM/PowerShell, with a fallback to
    # the legacy 'wmic' tool. 'wmic' is deprecated/removed on newer Windows
    # 11 builds, which silently made this whole check a no-op before.
    if platform.system() == 'Windows':
        devices_found: List[str] = []
        try:
            import subprocess
            result = subprocess.run(
                [
                    'powershell', '-NoProfile', '-Command',
                    "Get-CimInstance Win32_VideoController | Select-Object -ExpandProperty Name"
                ],
                capture_output=True,
                text=True,
                timeout=8,
            )
            if result.returncode == 0:
                devices_found = [line.strip() for line in result.stdout.strip().split('\n') if line.strip()]
        except Exception:
            devices_found = []

        if not devices_found:
            try:
                import subprocess
                result = subprocess.run(
                    ['wmic', 'path', 'win32_videocontroller', 'get', 'name'],
                    capture_output=True,
                    text=True,
                    timeout=5
                )
                if result.returncode == 0:
                    devices_found = [line.strip() for line in result.stdout.strip().split('\n') if line.strip()]
            except Exception:
                devices_found = []

        intel_devices = [d for d in devices_found if 'intel' in d.lower()]
        amd_devices = [d for d in devices_found if 'amd' in d.lower() or 'radeon' in d.lower()]

        if intel_devices:
            gpu_info['intel']['available'] = True
            gpu_info['intel']['devices'] = intel_devices
            gpu_info['available'] = True
            if not gpu_info['primary_gpu']:
                gpu_info['primary_gpu'] = 'intel'

        if amd_devices:
            gpu_info['amd']['available'] = True
            gpu_info['amd']['devices'] = amd_devices
            gpu_info['available'] = True
            if not gpu_info['primary_gpu']:
                gpu_info['primary_gpu'] = 'amd'
    
    # Check AMD GPU
    try:
        import subprocess
        result = subprocess.run(
            ['rocm-smi'],
            capture_output=True,
            text=True,
            timeout=5
        )
        if result.returncode == 0:
            gpu_info['amd']['available'] = True
            gpu_info['amd']['devices'] = [result.stdout.strip()]
            gpu_info['available'] = True
            if not gpu_info['primary_gpu']:
                gpu_info['primary_gpu'] = 'amd'
    except Exception:
        pass
    
    return gpu_info


def check_ffmpeg_available() -> bool:
    """
    Check if FFmpeg is available in system PATH
    
    Returns:
        True if FFmpeg is available
    """
    try:
        import subprocess
        result = subprocess.run(
            [FFMPEG_EXECUTABLE, '-version'],
            capture_output=True,
            timeout=5
        )
        return result.returncode == 0
    except FileNotFoundError:
        return False
    except Exception:
        return False


def check_ffprobe_available() -> bool:
    """
    Check if FFprobe is available in system PATH
    
    Returns:
        True if FFprobe is available
    """
    try:
        import subprocess
        result = subprocess.run(
            [FFMPEG_PROBE_EXECUTABLE, '-version'],
            capture_output=True,
            timeout=5
        )
        return result.returncode == 0
    except FileNotFoundError:
        return False
    except Exception:
        return False


def get_ffmpeg_version() -> Optional[str]:
    """
    Get FFmpeg version
    
    Returns:
        Version string or None if not available
    """
    try:
        import subprocess
        result = subprocess.run(
            [FFMPEG_EXECUTABLE, '-version'],
            capture_output=True,
            text=True,
            timeout=5
        )
        if result.returncode == 0:
            first_line = result.stdout.split('\n')[0]
            return first_line.split('version')[-1].strip().split()[0]
        return None
    except Exception:
        return None


def get_process_info(pid: int) -> Optional[Dict[str, any]]:
    """
    Get information about a process
    
    Args:
        pid: Process ID
    
    Returns:
        Dictionary with process information or None
    """
    try:
        process = psutil.Process(pid)
        return {
            'pid': process.pid,
            'name': process.name(),
            'status': process.status(),
            'cpu_percent': process.cpu_percent(interval=0.1),
            'memory_percent': process.memory_percent(),
            'memory_info': process.memory_info()._asdict(),
            'num_threads': process.num_threads(),
            'create_time': process.create_time(),
        }
    except Exception:
        return None


def is_running_on_windows() -> bool:
    """Check if running on Windows"""
    return platform.system() == 'Windows'


def is_running_on_mac() -> bool:
    """Check if running on macOS"""
    return platform.system() == 'Darwin'


def is_running_on_linux() -> bool:
    """Check if running on Linux"""
    return platform.system() == 'Linux'


def get_home_directory() -> str:
    """Get user home directory"""
    return os.path.expanduser('~')


def get_available_cpu_count() -> int:
    """Get number of available CPU cores"""
    return psutil.cpu_count(logical=True) or 1
