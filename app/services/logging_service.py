"""Logging service for PHOENIX Converter"""

import os
from pathlib import Path
from loguru import logger
from typing import Optional

from app.utils.constants import (
    LOGS_DIR,
    LOG_LEVEL,
    LOG_FORMAT,
    LOG_ROTATION,
    LOG_RETENTION,
)


class LoggingService:
    """Centralized logging service"""
    
    _instance: Optional['LoggingService'] = None
    _initialized: bool = False
    
    def __new__(cls) -> 'LoggingService':
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        """Initialize logging service"""
        if not LoggingService._initialized:
            self._setup_logging()
            LoggingService._initialized = True
    
    def _setup_logging(self) -> None:
        """Setup logging configuration"""
        # Ensure logs directory exists
        LOGS_DIR.mkdir(parents=True, exist_ok=True)
        
        # Remove default handler
        logger.remove()
        
        # Add file handler
        log_file = LOGS_DIR / 'phoenix.log'
        logger.add(
            str(log_file),
            level=LOG_LEVEL,
            format=LOG_FORMAT,
            rotation=LOG_ROTATION,
            retention=LOG_RETENTION,
            encoding='utf-8',
        )
        
        # Add console handler
        logger.add(
            lambda msg: print(msg, end=''),
            level=LOG_LEVEL,
            format=LOG_FORMAT,
        )
    
    @staticmethod
    def get_logger():
        """Get logger instance"""
        return logger
    
    @staticmethod
    def info(message: str, **kwargs) -> None:
        """Log info message"""
        logger.info(message, **kwargs)
    
    @staticmethod
    def warning(message: str, **kwargs) -> None:
        """Log warning message"""
        logger.warning(message, **kwargs)
    
    @staticmethod
    def error(message: str, **kwargs) -> None:
        """Log error message"""
        logger.error(message, **kwargs)
    
    @staticmethod
    def critical(message: str, **kwargs) -> None:
        """Log critical message"""
        logger.critical(message, **kwargs)
    
    @staticmethod
    def debug(message: str, **kwargs) -> None:
        """Log debug message"""
        logger.debug(message, **kwargs)
