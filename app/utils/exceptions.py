"""
Custom exceptions for PHOENIX Converter
"""


class PhoenixException(Exception):
    """Base exception for PHOENIX Converter"""
    
    def __init__(self, message: str, error_code: str = "PHOENIX_ERROR"):
        """
        Initialize PhoenixException
        
        Args:
            message: Error message
            error_code: Error code for identification
        """
        self.message = message
        self.error_code = error_code
        super().__init__(self.message)
    
    def __str__(self) -> str:
        return f"[{self.error_code}] {self.message}"


class ConversionException(PhoenixException):
    """Exception raised during conversion process"""
    
    def __init__(self, message: str, error_code: str = "CONVERSION_ERROR"):
        super().__init__(message, error_code)


class FFmpegException(ConversionException):
    """Exception raised by FFmpeg operations"""
    
    def __init__(self, message: str, returncode: int = None):
        self.returncode = returncode
        error_code = f"FFMPEG_ERROR_{returncode}" if returncode else "FFMPEG_ERROR"
        super().__init__(message, error_code)


class FileValidationException(ConversionException):
    """Exception raised during file validation"""
    
    def __init__(self, message: str, filepath: str = None):
        self.filepath = filepath
        super().__init__(message, "FILE_VALIDATION_ERROR")


class DatabaseException(PhoenixException):
    """Exception raised during database operations"""
    
    def __init__(self, message: str, error_code: str = "DATABASE_ERROR"):
        super().__init__(message, error_code)


class GPUException(PhoenixException):
    """Exception raised during GPU detection or operations"""
    
    def __init__(self, message: str, error_code: str = "GPU_ERROR"):
        super().__init__(message, error_code)


class DiskSpaceException(PhoenixException):
    """Exception raised when insufficient disk space"""
    
    def __init__(self, message: str, required_gb: float = None, available_gb: float = None):
        self.required_gb = required_gb
        self.available_gb = available_gb
        super().__init__(message, "DISK_SPACE_ERROR")


class ConfigException(PhoenixException):
    """Exception raised during configuration loading"""
    
    def __init__(self, message: str, config_file: str = None):
        self.config_file = config_file
        super().__init__(message, "CONFIG_ERROR")


class ProcessException(PhoenixException):
    """Exception raised during process execution"""
    
    def __init__(self, message: str, process_name: str = None):
        self.process_name = process_name
        super().__init__(message, "PROCESS_ERROR")


class TimeoutException(PhoenixException):
    """Exception raised when operation times out"""
    
    def __init__(self, message: str, timeout_seconds: float = None):
        self.timeout_seconds = timeout_seconds
        super().__init__(message, "TIMEOUT_ERROR")
