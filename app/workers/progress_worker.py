"""Worker thread for progress tracking"""

from PySide6.QtCore import QThread, Signal
import time

from app.services.logging_service import LoggingService
from app.utils.constants import PROGRESS_UPDATE_INTERVAL


class ProgressWorker(QThread):
    """Worker thread for progress tracking"""
    
    # Signals
    progress_updated = Signal(float)  # progress percentage
    time_remaining = Signal(int)  # seconds remaining
    
    def __init__(self, total_duration: float):
        """Initialize progress worker"""
        super().__init__()
        self._total_duration = total_duration
        self._elapsed_time = 0.0
        self._is_running = True
        self._logger = LoggingService.get_logger()
    
    def run(self) -> None:
        """Run progress tracking loop"""
        try:
            start_time = time.time()
            
            while self._is_running and self._elapsed_time < self._total_duration:
                self._elapsed_time = time.time() - start_time
                
                # Calculate progress
                progress = (self._elapsed_time / self._total_duration) * 100.0
                progress = min(progress, 99.9)  # Don't reach 100% until actually completed
                
                self.progress_updated.emit(progress)
                
                # Calculate time remaining
                time_remaining = int(self._total_duration - self._elapsed_time)
                self.time_remaining.emit(max(time_remaining, 0))
                
                # Sleep before next update
                time.sleep(PROGRESS_UPDATE_INTERVAL / 1000.0)
        
        except Exception as e:
            self._logger.error(f"Progress worker error: {e}")
    
    def stop(self) -> None:
        """Stop progress worker"""
        self._is_running = False
