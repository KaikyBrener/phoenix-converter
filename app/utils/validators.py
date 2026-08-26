"""
Validators for file and input validation
"""

import os
import mimetypes
from pathlib import Path
from typing import Tuple

from .constants import (
    SUPPORTED_INPUT_FORMATS,
    SUPPORTED_OUTPUT_FORMATS,
    ALL_SUPPORTED_FORMATS,
    MIN_DISK_SPACE_GB,
)
from .exceptions import (
    FileValidationException,
    DiskSpaceException,
)


def validate_file_extension(
    filepath: str,
    allowed_formats: list = None,
    strict: bool = True
) -> bool:
    """
    Validate if file has supported extension
    
    Args:
        filepath: Path to file
        allowed_formats: List of allowed extensions
        strict: If True, raise exception on invalid extension
    
    Returns:
        True if valid, False otherwise (or raises exception)
    
    Raises:
        FileValidationException: If file extension is not supported
    """
    if not allowed_formats:
        allowed_formats = ALL_SUPPORTED_FORMATS
    
    file_ext = Path(filepath).suffix.lstrip('.').lower()
    
    is_valid = file_ext in allowed_formats
    
    if not is_valid and strict:
        raise FileValidationException(
            f"Formato de arquivo não suportado: {file_ext}. "
            f"Formatos aceitos: {', '.join(allowed_formats)}",
            filepath
        )
    
    return is_valid


def validate_input_file(filepath: str) -> Tuple[bool, str]:
    """
    Validate input file for conversion
    
    Args:
        filepath: Path to input file
    
    Returns:
        Tuple of (is_valid, error_message)
    """
    # Check if file exists
    if not os.path.exists(filepath):
        return False, f"Arquivo não encontrado: {filepath}"
    
    # Check if it's a file
    if not os.path.isfile(filepath):
        return False, f"Caminho não é um arquivo: {filepath}"
    
    # Check file size (not 0 bytes)
    file_size = os.path.getsize(filepath)
    if file_size == 0:
        return False, f"Arquivo vazio: {filepath}"
    
    # Check if file has valid extension
    try:
        validate_file_extension(filepath, strict=True)
    except FileValidationException as e:
        return False, str(e)
    
    # Check if file is readable
    if not os.access(filepath, os.R_OK):
        return False, f"Arquivo não é legível: {filepath}"
    
    return True, "OK"


def validate_output_path(
    output_path: str,
    allow_overwrite: bool = False
) -> Tuple[bool, str]:
    """
    Validate output path for conversion
    
    Args:
        output_path: Path to output file
        allow_overwrite: If False, raise exception if file exists
    
    Returns:
        Tuple of (is_valid, error_message)
    """
    output_path_obj = Path(output_path)
    output_dir = output_path_obj.parent
    
    # Check if directory exists
    if not output_dir.exists():
        try:
            output_dir.mkdir(parents=True, exist_ok=True)
        except Exception as e:
            return False, f"Não foi possível criar diretório de saída: {e}"
    
    # Check if directory is writable
    if not os.access(output_dir, os.W_OK):
        return False, f"Diretório de saída não é gravável: {output_dir}"
    
    # Check if output file already exists
    if output_path_obj.exists() and not allow_overwrite:
        return False, f"Arquivo de saída já existe: {output_path}"
    
    return True, "OK"


def validate_output_format(output_format: str) -> bool:
    """
    Validate output format
    
    Args:
        output_format: Output file extension
    
    Returns:
        True if format is supported
    
    Raises:
        FileValidationException: If format is not supported
    """
    all_formats = (
        SUPPORTED_OUTPUT_FORMATS['video'] + 
        SUPPORTED_OUTPUT_FORMATS['audio']
    )
    
    format_clean = output_format.lstrip('.').lower()
    
    if format_clean not in all_formats:
        raise FileValidationException(
            f"Formato de saída não suportado: {format_clean}. "
            f"Formatos aceitos: {', '.join(all_formats)}"
        )
    
    return True


def validate_disk_space(
    target_path: str,
    required_gb: float = MIN_DISK_SPACE_GB
) -> Tuple[bool, str]:
    """
    Validate if target path has enough disk space
    
    Args:
        target_path: Path to check disk space
        required_gb: Required space in GB
    
    Returns:
        Tuple of (has_space, message)
    
    Raises:
        DiskSpaceException: If insufficient disk space
    """
    import shutil
    
    try:
        stat = shutil.disk_usage(target_path)
        available_gb = stat.free / (1024 ** 3)
        
        if available_gb < required_gb:
            raise DiskSpaceException(
                f"Espaço em disco insuficiente. "
                f"Necessário: {required_gb}GB, Disponível: {available_gb:.2f}GB",
                required_gb=required_gb,
                available_gb=available_gb
            )
        
        return True, f"Espaço disponível: {available_gb:.2f}GB"
    
    except DiskSpaceException:
        raise
    except Exception as e:
        return False, f"Erro ao verificar espaço em disco: {e}"


def validate_filename(filename: str, max_length: int = 255) -> Tuple[bool, str]:
    """
    Validate filename
    
    Args:
        filename: Filename to validate
        max_length: Maximum filename length
    
    Returns:
        Tuple of (is_valid, message)
    """
    if not filename:
        return False, "Nome de arquivo vazio"
    
    if len(filename) > max_length:
        return False, f"Nome de arquivo muito longo (máx: {max_length})"
    
    # Check for invalid characters (Windows)
    invalid_chars = '<>:"/\\|?*'
    if any(char in filename for char in invalid_chars):
        return False, f"Nome de arquivo contém caracteres inválidos: {invalid_chars}"
    
    return True, "OK"


def is_video_file(filepath: str) -> bool:
    """Check if file is a video file"""
    file_ext = Path(filepath).suffix.lstrip('.').lower()
    return file_ext in SUPPORTED_INPUT_FORMATS['video']


def is_audio_file(filepath: str) -> bool:
    """Check if file is an audio file"""
    file_ext = Path(filepath).suffix.lstrip('.').lower()
    return file_ext in SUPPORTED_INPUT_FORMATS['audio']


def get_file_mime_type(filepath: str) -> str:
    """Get MIME type of file"""
    mime_type, _ = mimetypes.guess_type(filepath)
    return mime_type or "application/octet-stream"
