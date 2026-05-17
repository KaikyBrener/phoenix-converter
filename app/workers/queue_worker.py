"""Worker thread for queue management"""

from typing import Optional, Callable
from PySide6.QtCore import QThread, Signal
import time

from app.services.queue_service import QueueService
from app.services.logging_service import LoggingService
from app.utils.constants import QUEUE_CHECK_INTERVAL


class QueueWorker(QThread):
    """Worker thread for queue management"""
    
    # Signals
    queue_status_changed = Signal(dict)  # queue status
    item_ready = Signal(object)  # next queue item
    
    def __init__(self):
        """Initialize queue worker"""
        super().__init__()
        self._queue_service = QueueService()
        self._logger = LoggingService.get_logger()
        self._is_running = True
    
    def run(self) -> None:
        """Run queue management loop"""
        try:
            self._logger.info("Queue worker started")
            
            while self._is_running:
                # Get queue status
                status = self._queue_service.get_queue_status()
                self.queue_status_changed.emit(status)
                
                # Check for next item
                next_item = self._queue_service.get_next_task()
                if next_item:
                    self.item_ready.emit(next_item)
                
                # Sleep before next check
                time.sleep(QUEUE_CHECK_INTERVAL / 1000.0)
        
        except Exception as e:
            self._logger.error(f"Queue worker error: {e}")
        finally:
            self._logger.info("Queue worker stopped")
    
    def stop(self) -> None:
        """Stop queue worker"""
        self._is_running = False
