"""
System utility functions
"""

import os
import sys
import platform
import psutil
from typing import Dict, Optional, List

from .constants import FFMPEG_EXECUTABLE, FFMPEG_PROBE_EXECUTABLE
from .exceptions import GPUException
from .process_utils import subprocess_kwargs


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


def classify_gpu_names(names: List[str]) -> Dict[str, List[str]]:
    """Group video controller names by vendor ('nvidia', 'intel', 'amd')"""
    vendors: Dict[str, List[str]] = {'nvidia': [], 'intel': [], 'amd': []}
    for name in names:
        lowered = name.lower()
        if 'nvidia' in lowered or 'geforce' in lowered or 'quadro' in lowered:
            vendors['nvidia'].append(name)
        elif 'intel' in lowered:
            vendors['intel'].append(name)
        elif 'amd' in lowered or 'radeon' in lowered or lowered.startswith('ati '):
            vendors['amd'].append(name)
    return vendors


def parse_video_controller_names(output: str) -> List[str]:
    """Parse the output of PowerShell/WMIC listing video controller names"""
    names = []
    for line in output.splitlines():
        line = line.strip()
        if line and line.lower() != 'name':  # WMIC prints a "Name" header
            names.append(line)
    return names


def _run_text(command: List[str], timeout: int = 10) -> Optional[str]:
    """Run a command and return its stdout, or None if it is missing/fails"""
    import subprocess
    try:
        result = subprocess.run(
            command, capture_output=True, timeout=timeout, **subprocess_kwargs(text=True)
        )
    except Exception:
        return None
    return result.stdout if result.returncode == 0 else None


def _windows_video_controllers() -> List[str]:
    """Names of the video controllers on Windows (WMIC is gone from recent Windows 11)"""
    output = _run_text([
        'powershell', '-NoProfile', '-NonInteractive', '-Command',
        'Get-CimInstance Win32_VideoController | ForEach-Object { $_.Name }',
    ])
    if output is None:
        output = _run_text(['wmic', 'path', 'win32_videocontroller', 'get', 'name'])
    return parse_video_controller_names(output or '')


def get_gpu_info() -> Dict[str, any]:
    """
    Detect GPUs by vendor. Detection only tells which vendors are present; whether a
    hardware encoder actually works is decided by GPUService (it test-encodes).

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

    found: Dict[str, List[str]] = {'nvidia': [], 'intel': [], 'amd': []}

    # NVIDIA: the driver's own tool is the most reliable signal on every platform
    output = _run_text(['nvidia-smi', '--list-gpus'], timeout=5)
    if output and output.strip():
        found['nvidia'] = [line.strip() for line in output.strip().splitlines() if line.strip()]

    if platform.system() == 'Windows':
        for vendor, devices in classify_gpu_names(_windows_video_controllers()).items():
            if devices and not found[vendor]:
                found[vendor] = devices
    else:
        output = _run_text(['rocm-smi'], timeout=5)
        if output and output.strip():
            found['amd'] = [output.strip()]

    # Discrete GPUs first: they are the ones worth encoding on
    for vendor in ('nvidia', 'amd', 'intel'):
        if found[vendor]:
            gpu_info[vendor] = {'available': True, 'devices': found[vendor]}
            gpu_info['devices'].extend(found[vendor])
            gpu_info['available'] = True
            if not gpu_info['primary_gpu']:
                gpu_info['primary_gpu'] = vendor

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
            timeout=5,
            **subprocess_kwargs()
        )
        return result.returncode == 0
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
            timeout=5,
            **subprocess_kwargs()
        )
        return result.returncode == 0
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
            **subprocess_kwargs(text=True),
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
