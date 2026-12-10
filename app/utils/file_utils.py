"""
File utility functions
"""

import os
import shutil
from pathlib import Path
from typing import Optional, Tuple
from datetime import datetime, timedelta

from .constants import FILE_SIZE_UNITS


def format_file_size(size_bytes: int, decimal_places: int = 2) -> str:
    """
    Format file size in human readable format
    
    Args:
        size_bytes: Size in bytes
        decimal_places: Number of decimal places
    
    Returns:
        Formatted file size string
    """
    if size_bytes == 0:
        return "0 B"
    
    size = float(size_bytes)
    for unit in FILE_SIZE_UNITS:
        if size < 1024.0:
            return f"{size:.{decimal_places}f} {unit}"
        size /= 1024.0
    
    return f"{size:.{decimal_places}f} {FILE_SIZE_UNITS[-1]}"


def get_file_info(filepath: str) -> dict:
    """
    Get detailed information about a file
    
    Args:
        filepath: Path to file
    
    Returns:
        Dictionary with file information
    """
    path = Path(filepath)
    
    try:
        stat = path.stat()
        
        return {
            'path': str(path.absolute()),
            'name': path.name,
            'extension': path.suffix.lstrip('.').lower(),
            'size_bytes': stat.st_size,
            'size_formatted': format_file_size(stat.st_size),
            'created': datetime.fromtimestamp(stat.st_ctime),
            'modified': datetime.fromtimestamp(stat.st_mtime),
            'accessed': datetime.fromtimestamp(stat.st_atime),
            'is_file': path.is_file(),
            'is_dir': path.is_dir(),
            'is_symlink': path.is_symlink(),
            'parent_dir': str(path.parent),
        }
    except Exception as e:
        return {
            'path': str(path.absolute()),
            'name': path.name,
            'error': str(e)
        }


def get_safe_filename(filename: str, max_length: int = 255) -> str:
    """
    Get safe filename by removing/replacing invalid characters
    
    Args:
        filename: Original filename
        max_length: Maximum length
    
    Returns:
        Safe filename
    """
    # Remove invalid characters
    invalid_chars = '<>:"/\\|?*'
    safe_name = filename
    
    for char in invalid_chars:
        safe_name = safe_name.replace(char, '_')
    
    # Remove leading/trailing spaces and dots
    safe_name = safe_name.strip('. ')
    
    # Truncate if too long
    if len(safe_name) > max_length:
        name_part = safe_name[:max_length - 20]
        ext_part = safe_name[max_length - 20:]
        safe_name = name_part.rstrip() + ext_part
    
    return safe_name


def ensure_unique_filename(filepath: str) -> str:
    """
    Ensure filename is unique by appending number if file exists
    
    Args:
        filepath: Original file path
    
    Returns:
        Unique file path
    """
    path = Path(filepath)
    
    if not path.exists():
        return str(path)
    
    counter = 1
    stem = path.stem
    suffix = path.suffix
    parent = path.parent
    
    while True:
        new_name = f"{stem}_{counter}{suffix}"
        new_path = parent / new_name
        
        if not new_path.exists():
            return str(new_path)
        
        counter += 1


def display_file_name(filepath: str) -> str:
    """Last part of a path written with "/" or "\\" (the file dialog and Path() disagree on Windows)"""
    return str(filepath or "").replace("\\", "/").rstrip("/").split("/")[-1]


def path_key(filepath: str) -> str:
    """Comparable form of a path: absolute, and case-insensitive where the OS is (Windows)"""
    return os.path.normcase(os.path.abspath(str(filepath)))


def reserve_output_path(output_dir: str, stem: str, extension: str, taken: set) -> Path:
    """Pick "<stem>.<ext>", or "<stem> (n).<ext>", free on disk AND not in ``taken``.

    ``taken`` holds path_key() of destinations already promised to queued conversions (they do
    not exist on disk yet); the chosen path is added to it, so a batch never repeats a name.
    """
    candidate = Path(output_dir) / f"{stem}.{extension}"
    counter = 1
    while candidate.exists() or path_key(candidate) in taken:
        candidate = Path(output_dir) / f"{stem} ({counter}).{extension}"
        counter += 1
    taken.add(path_key(candidate))
    return candidate


def cleanup_temp_files(
    temp_dir: str,
    retention_days: int = 1
) -> Tuple[int, int]:
    """
    Clean up old temporary files
    
    Args:
        temp_dir: Temporary directory path
        retention_days: Retention period in days
    
    Returns:
        Tuple of (deleted_count, failed_count)
    """
    if not os.path.exists(temp_dir):
        return 0, 0
    
    deleted_count = 0
    failed_count = 0
    cutoff_time = datetime.now() - timedelta(days=retention_days)
    
    try:
        for filename in os.listdir(temp_dir):
            filepath = os.path.join(temp_dir, filename)
            
            try:
                # Check modification time
                mtime = datetime.fromtimestamp(os.path.getmtime(filepath))
                
                if mtime < cutoff_time:
                    if os.path.isfile(filepath):
                        os.remove(filepath)
                    elif os.path.isdir(filepath):
                        shutil.rmtree(filepath)
                    
                    deleted_count += 1
            
            except Exception:
                failed_count += 1
    
    except Exception:
        pass
    
    return deleted_count, failed_count


def delete_file_safe(filepath: str, force: bool = False) -> Tuple[bool, str]:
    """
    Safely delete a file
    
    Args:
        filepath: Path to file
        force: Force delete even if in use
    
    Returns:
        Tuple of (success, message)
    """
    try:
        path = Path(filepath)
        
        if not path.exists():
            return True, "Arquivo não encontrado"
        
        if not path.is_file():
            return False, "Caminho não é um arquivo"
        
        path.unlink()
        return True, f"Arquivo deletado: {filepath}"
    
    except PermissionError:
        return False, f"Permissão negada ao deletar: {filepath}"
    except Exception as e:
        return False, f"Erro ao deletar: {e}"


def create_backup(filepath: str, backup_dir: Optional[str] = None) -> Tuple[bool, str]:
    """
    Create backup of a file
    
    Args:
        filepath: Path to file to backup
        backup_dir: Backup directory (optional)
    
    Returns:
        Tuple of (success, backup_path_or_message)
    """
    try:
        path = Path(filepath)
        
        if not path.exists():
            return False, "Arquivo não encontrado"
        
        if backup_dir is None:
            backup_dir = path.parent
        
        backup_path = Path(backup_dir) / f"{path.name}.backup"
        shutil.copy2(filepath, str(backup_path))
        
        return True, str(backup_path)
    
    except Exception as e:
        return False, f"Erro ao criar backup: {e}"


def get_directory_size(directory: str) -> int:
    """
    Get total size of directory and its contents
    
    Args:
        directory: Directory path
    
    Returns:
        Total size in bytes
    """
    total_size = 0
    
    try:
        for dirpath, dirnames, filenames in os.walk(directory):
            for filename in filenames:
                filepath = os.path.join(dirpath, filename)
                if os.path.exists(filepath):
                    total_size += os.path.getsize(filepath)
    
    except Exception:
        pass
    
    return total_size


def count_files_in_directory(directory: str, extension: Optional[str] = None) -> int:
    """
    Count files in directory
    
    Args:
        directory: Directory path
        extension: Optional file extension filter
    
    Returns:
        Number of files
    """
    count = 0
    
    try:
        for item in Path(directory).rglob('*'):
            if item.is_file():
                if extension is None or item.suffix.lstrip('.').lower() == extension.lstrip('.').lower():
                    count += 1
    
    except Exception:
        pass
    
    return count


def move_file(source: str, destination: str, overwrite: bool = False) -> Tuple[bool, str]:
    """
    Move a file to destination
    
    Args:
        source: Source file path
        destination: Destination file path
        overwrite: Allow overwriting existing file
    
    Returns:
        Tuple of (success, message)
    """
    try:
        src_path = Path(source)
        dst_path = Path(destination)
        
        if not src_path.exists():
            return False, "Arquivo de origem não encontrado"
        
        if dst_path.exists() and not overwrite:
            return False, "Arquivo de destino já existe"
        
        # Ensure destination directory exists
        dst_path.parent.mkdir(parents=True, exist_ok=True)
        
        src_path.rename(dst_path)
        return True, f"Arquivo movido: {destination}"
    
    except Exception as e:
        return False, f"Erro ao mover arquivo: {e}"
