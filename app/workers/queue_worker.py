"""Worker thread for queue management"""

from typing import Optional
from PySide6.QtCore import QThread, Signal
import time
from pathlib import Path

from app.services.queue_service import QueueService
from app.services.conversion_service import ConversionService
from app.services.logging_service import LoggingService
from app.utils.constants import QUEUE_CHECK_INTERVAL, ConversionState


class QueueWorker(QThread):
    """Worker thread for queue management"""
    
    # Signals
    queue_status_changed = Signal(dict)  # queue status
    task_started = Signal(str)  # task_id
    task_progress = Signal(str, float)  # task_id, progress
    task_finished = Signal(str, bool, str)  # task_id, success, message
    
    def __init__(self):
        """Initialize queue worker"""
        super().__init__()
        self._queue_service = QueueService()
        self._conversion_service = ConversionService()
        self._logger = LoggingService.get_logger()
        self._is_running = True
        self._is_processing = False
    
    def run(self) -> None:
        """Run queue management loop"""
        try:
            self._logger.info("Queue worker started")
            
            while self._is_running:
                # Get queue status
                status = self._queue_service.get_queue_status()
                self.queue_status_changed.emit(status)
                
                if not self._is_processing:
                    next_item = self._queue_service.get_next_task()
                    if next_item:
                        self._process_item(next_item)
                
                time.sleep(QUEUE_CHECK_INTERVAL / 1000.0)
        
        except Exception as e:
            self._logger.error(f"Queue worker error: {e}")
        finally:
            self._logger.info("Queue worker stopped")
    
    def _process_item(self, queue_item) -> None:
        """Process a single queue item"""
        task = self._queue_service.get_task(queue_item.task_id)
        if not task:
            self._queue_service.mark_failed(queue_item.task_id, "Tarefa não encontrada")
            return
        
        self._is_processing = True
        self.task_started.emit(queue_item.task_id)
        
        def progress_callback(progress: float) -> None:
            self.task_progress.emit(queue_item.task_id, progress)
        
        success, message = self._conversion_service.start_conversion(
            task=task,
            progress_callback=progress_callback,
        )
        
        # Ensure output exists when successful
        if success:
            output_path = Path(task.output_path)
            if not output_path.exists() or output_path.stat().st_size == 0:
                success = False
                message = "Arquivo de saída não foi criado"
        
        if success:
            self._queue_service.mark_completed(queue_item.task_id)
        else:
            self._queue_service.mark_failed(queue_item.task_id, message)
        
        self.task_finished.emit(queue_item.task_id, success, message)
        self._is_processing = False
    
    def stop(self) -> None:
        """Stop queue worker"""
        self._is_running = False
