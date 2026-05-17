"""Worker thread for conversion operations"""

from typing import Optional, Callable
from PySide6.QtCore import QThread, Signal
import time

from app.models.conversion_model import ConversionTask
from app.services.conversion_service import ConversionService
from app.services.logging_service import LoggingService


class ConversionWorker(QThread):
    """Worker thread for video conversion"""
    
    # Signals
    progress_updated = Signal(float)  # progress percentage
    conversion_completed = Signal(bool, str)  # success, message
    conversion_failed = Signal(str)  # error message
    
    def __init__(self, task: ConversionTask):
        """Initialize conversion worker"""
        super().__init__()
        self._task = task
        self._conversion_service = ConversionService()
        self._logger = LoggingService.get_logger()
        self._is_running = True
    
    def run(self) -> None:
        """Run conversion process"""
        try:
            self._logger.info(f"Starting conversion: {self._task.task_id}")
            
            def progress_callback(progress: float):
                self.progress_updated.emit(progress)
            
            success, message = self._conversion_service.start_conversion(
                task=self._task,
                progress_callback=progress_callback,
            )
            
            if success:
                self._logger.info(f"Conversion completed: {self._task.task_id}")
                self.conversion_completed.emit(True, message)
            else:
                self._logger.error(f"Conversion failed: {message}")
                self.conversion_failed.emit(message)
        
        except Exception as e:
            error_msg = str(e)
            self._logger.error(f"Conversion error: {error_msg}")
            self.conversion_failed.emit(error_msg)
    
    def stop(self) -> None:
        """Stop conversion worker"""
        self._is_running = False
