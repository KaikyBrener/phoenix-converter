"""Queue management service"""

from typing import Optional, List, Dict
from datetime import datetime
import threading
from queue import Empty, PriorityQueue

from app.models.queue_model import QueueItem
from app.models.conversion_model import ConversionTask
from app.utils.constants import ConversionState
from .logging_service import LoggingService


class QueueService:
    """Service for managing conversion queue"""
    
    _instance: Optional['QueueService'] = None
    _logger = LoggingService.get_logger()
    _lock = threading.RLock()
    
    def __new__(cls) -> 'QueueService':
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        """Initialize queue service"""
        self._queue: PriorityQueue = PriorityQueue()
        self._queue_dict: Dict[str, QueueItem] = {}
        self._task_dict: Dict[str, ConversionTask] = {}
        self._processing = False
    
    def add_to_queue(
        self,
        task: ConversionTask,
        priority: int = 0,
    ) -> QueueItem:
        """Add task to conversion queue"""
        with self._lock:
            queue_item = QueueItem(
                task_id=task.task_id,
                input_path=task.input_path,
                output_path=task.output_path,
                output_format=task.output_format,
                state=ConversionState.QUEUED.value,
                priority=priority,
            )
            
            self._queue.put(queue_item)
            self._queue_dict[task.task_id] = queue_item
            self._task_dict[task.task_id] = task
            
            self._logger.info(f"Task adicionada à fila: {task.task_id}")
            return queue_item
    
    def get_task(self, task_id: str) -> Optional[ConversionTask]:
        """Get full ConversionTask by task_id"""
        with self._lock:
            return self._task_dict.get(task_id)
    
    def get_next_task(self) -> Optional[QueueItem]:
        """Get next task from queue"""
        with self._lock:
            try:
                queue_item = self._queue.get_nowait()
                queue_item.state = ConversionState.PROCESSING.value
                queue_item.started_at = datetime.now()
                queue_item.updated_at = datetime.now()
                return queue_item
            except Empty:
                return None
    
    def mark_completed(self, task_id: str) -> None:
        """Mark task as completed"""
        with self._lock:
            if task_id in self._queue_dict:
                self._queue_dict[task_id].state = ConversionState.COMPLETED.value
                self._queue_dict[task_id].completed_at = datetime.now()
                self._queue_dict[task_id].updated_at = datetime.now()
                self._logger.info(f"Task marcada como completa: {task_id}")
    
    def mark_failed(self, task_id: str, error_message: str) -> None:
        """Mark task as failed"""
        with self._lock:
            if task_id in self._queue_dict:
                queue_item = self._queue_dict[task_id]
                queue_item.error_message = error_message
                queue_item.updated_at = datetime.now()
                
                # Retry logic
                if queue_item.retry_count < queue_item.max_retries:
                    queue_item.retry_count += 1
                    queue_item.state = ConversionState.QUEUED.value
                    self._queue.put(queue_item)
                    self._logger.warning(
                        f"Task recolocada na fila: {task_id} (tentativa {queue_item.retry_count})"
                    )
                else:
                    queue_item.state = ConversionState.FAILED.value
                    self._logger.error(f"Task falhou permanentemente: {task_id}")
                    
    def mark_cancelled(self, task_id: str) -> None:
        """Mark task as cancelled"""
        with self._lock:
            if task_id in self._queue_dict:
                self._queue_dict[task_id].state = ConversionState.CANCELLED.value
                self._queue_dict[task_id].updated_at = datetime.now()
                self._logger.info(f"Task marcada como cancelada: {task_id}")
                
    def mark_paused(self, task_id: str) -> None:
        """Mark task as paused"""
        with self._lock:
            if task_id in self._queue_dict:
                self._queue_dict[task_id].state = ConversionState.PAUSED.value
                self._queue_dict[task_id].updated_at = datetime.now()
                self._logger.info(f"Task marcada como pausada: {task_id}")
                
    def resume_task(self, task_id: str) -> None:
        """Resume a paused task"""
        with self._lock:
            if task_id in self._queue_dict:
                if self._queue_dict[task_id].state == ConversionState.PAUSED.value:
                    self._queue_dict[task_id].state = ConversionState.PROCESSING.value
                    self._queue_dict[task_id].updated_at = datetime.now()
                    self._logger.info(f"Task marcada como em processamento (resumed): {task_id}")
    
    def get_queue_status(self) -> Dict:
        """Get queue status"""
        with self._lock:
            total = len(self._queue_dict)
            pending = sum(1 for item in self._queue_dict.values() if item.state == ConversionState.PENDING.value)
            queued = sum(1 for item in self._queue_dict.values() if item.state == ConversionState.QUEUED.value)
            processing = sum(1 for item in self._queue_dict.values() if item.state == ConversionState.PROCESSING.value)
            completed = sum(1 for item in self._queue_dict.values() if item.state == ConversionState.COMPLETED.value)
            failed = sum(1 for item in self._queue_dict.values() if item.state == ConversionState.FAILED.value)
            
            return {
                'total': total,
                'pending': pending,
                'queued': queued,
                'processing': processing,
                'completed': completed,
                'failed': failed,
            }
    
    def get_all_items(self) -> List[QueueItem]:
        """Get all queue items"""
        with self._lock:
            return list(self._queue_dict.values())
    
    def clear_completed(self) -> int:
        """Clear completed items from queue"""
        with self._lock:
            completed_items = [
                task_id for task_id, item in self._queue_dict.items()
                if item.state == ConversionState.COMPLETED.value
            ]
            
            for task_id in completed_items:
                del self._queue_dict[task_id]
                if task_id in self._task_dict:
                    del self._task_dict[task_id]
            
            return len(completed_items)
