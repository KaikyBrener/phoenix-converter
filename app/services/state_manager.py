"""State Management Service - Single Source of Truth"""

from typing import Optional, List, Dict, Set
from datetime import datetime
import threading
from queue import Empty, PriorityQueue

from PySide6.QtCore import QObject, Signal

from app.models.queue_model import QueueItem
from app.models.conversion_model import ConversionTask
from app.utils.constants import ConversionState
from app.utils.file_utils import path_key
from .logging_service import LoggingService


class ConversionStateManager(QObject):
    """Centralized State Manager for all conversion operations"""
    
    # Global Signals for UI and Notifications
    state_changed = Signal(dict)           # Emits the whole queue status
    job_queued = Signal(str)               # task_id
    job_started = Signal(str)              # task_id
    job_completed = Signal(str, str)       # task_id, output_path
    job_failed = Signal(str, str)          # task_id, error_message
    job_canceled = Signal(str)             # task_id
    job_paused = Signal(str)               # task_id
    job_resumed = Signal(str)              # task_id
    progress_updated = Signal(str, float)  # task_id, progress
    
    _instance: Optional['ConversionStateManager'] = None
    _logger = LoggingService.get_logger()
    
    MAX_QUEUE_CAPACITY = 1000
    
    def __new__(cls) -> 'ConversionStateManager':
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        """Initialize state manager"""
        if self._initialized:
            return
            
        super().__init__()
        self._queue: PriorityQueue = PriorityQueue()
        self._queue_dict: Dict[str, QueueItem] = {}
        self._task_dict: Dict[str, ConversionTask] = {}
        
        # Synchronization mechanisms
        self._lock = threading.RLock()
        self.condition = threading.Condition(self._lock)

        # False once the app is closing: no new task may enter the queue
        self._accepting = True
        
        self._initialized = True
    
    def add_to_queue(
        self,
        task: ConversionTask,
        priority: int = 0,
    ) -> QueueItem:
        """Add task to conversion queue with backpressure"""
        with self.condition:
            if not self._accepting:
                raise RuntimeError("O aplicativo está sendo encerrado: nenhuma conversão nova.")
            if len(self._queue_dict) >= self.MAX_QUEUE_CAPACITY:
                # Finished tasks only take room: drop them before refusing new work
                self.clear_completed()
            if len(self._queue_dict) >= self.MAX_QUEUE_CAPACITY:
                raise BufferError("A fila de conversão atingiu a capacidade máxima. Aguarde.")
                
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
            
            # Notify scheduler that a new item is available
            self.condition.notify()
            
            # Emit signals
            self.job_queued.emit(task.task_id)
            self.broadcast_state()
            
            return queue_item
    
    def get_task(self, task_id: str) -> Optional[ConversionTask]:
        """Get full ConversionTask by task_id"""
        with self._lock:
            return self._task_dict.get(task_id)
    
    def get_queue_item(self, task_id: str) -> Optional[QueueItem]:
        """Get QueueItem by task_id"""
        with self._lock:
            return self._queue_dict.get(task_id)
            
    def get_next_task(self) -> Optional[QueueItem]:
        """Get next runnable task from queue (skips tasks cancelled while waiting)"""
        with self._lock:
            while True:
                try:
                    queue_item = self._queue.get_nowait()
                except Empty:
                    return None

                if queue_item.state != ConversionState.QUEUED.value:
                    continue

                queue_item.state = ConversionState.PROCESSING.value
                queue_item.started_at = datetime.now()
                queue_item.updated_at = datetime.now()

                self.job_started.emit(queue_item.task_id)
                self.broadcast_state()
                return queue_item

    def update_progress(self, task_id: str, progress: float) -> None:
        """Update task progress (called by workers)"""
        with self._lock:
            item = self._queue_dict.get(task_id)
            if item is not None:
                item.progress = progress
        # This is safe to emit from a worker thread, PyQt will marshal it across thread boundaries.
        self.progress_updated.emit(task_id, progress)
    
    def mark_completed(self, task_id: str) -> None:
        """Mark task as completed"""
        with self.condition:
            if task_id in self._queue_dict:
                item = self._queue_dict[task_id]
                item.state = ConversionState.COMPLETED.value
                item.progress = 100.0
                item.completed_at = datetime.now()
                item.updated_at = datetime.now()
                self._logger.info(f"Task marcada como completa: {task_id}")
                
                self.job_completed.emit(task_id, item.output_path)
                self.broadcast_state()
                
                # Notify scheduler that pool capacity might be freed
                self.condition.notify()
    
    def mark_failed(self, task_id: str, error_message: str, force_fail: bool = False) -> None:
        """Mark task as failed with Intelligent Retry Support"""
        with self.condition:
            if task_id in self._queue_dict:
                queue_item = self._queue_dict[task_id]

                # The worker reports a user cancellation as a failure; it must
                # neither be retried nor overwrite the CANCELLED state.
                if queue_item.state == ConversionState.CANCELLED.value:
                    return

                queue_item.error_message = error_message
                queue_item.updated_at = datetime.now()
                
                # Intelligent Retry logic
                if not force_fail and queue_item.retry_count < queue_item.max_retries:
                    queue_item.retry_count += 1
                    queue_item.state = ConversionState.QUEUED.value
                    
                    # Check for corruption for fallback codecs
                    if "CORRUPTION_DETECTED" in error_message:
                        self._logger.warning("Corrupção detectada, aplicando profile de fallback (ultrafast+ignore_err)")
                        task = self._task_dict.get(task_id)
                        if task:
                            task.video_codec = "libx264"
                            task.preset = "ultrafast"
                    
                    self._queue.put(queue_item)
                    self._logger.warning(
                        f"Task recolocada na fila: {task_id} (tentativa {queue_item.retry_count})"
                    )
                    # Notify scheduler that an item was re-queued
                    self.condition.notify()
                else:
                    queue_item.state = ConversionState.FAILED.value
                    self._logger.error(f"Task falhou permanentemente: {task_id} - {error_message}")
                    self.job_failed.emit(task_id, error_message)
                    
                    # Notify scheduler that pool capacity might be freed
                    self.condition.notify()
                    
                self.broadcast_state()
                    
    def mark_cancelled(self, task_id: str) -> None:
        """Mark task as cancelled"""
        with self.condition:
            if task_id in self._queue_dict:
                self._queue_dict[task_id].state = ConversionState.CANCELLED.value
                self._queue_dict[task_id].updated_at = datetime.now()
                self._logger.info(f"Task marcada como cancelada: {task_id}")
                
                self.job_canceled.emit(task_id)
                self.broadcast_state()
                
                # Notify scheduler that pool capacity might be freed
                self.condition.notify()
                
    def mark_paused(self, task_id: str) -> bool:
        """Mark a running task as paused. Returns False (no-op) for any other state"""
        with self._lock:
            if (
                task_id in self._queue_dict
                and self._queue_dict[task_id].state == ConversionState.PROCESSING.value
            ):
                self._queue_dict[task_id].state = ConversionState.PAUSED.value
                self._queue_dict[task_id].updated_at = datetime.now()
                self._logger.info(f"Task marcada como pausada: {task_id}")
                
                self.job_paused.emit(task_id)
                self.broadcast_state()
                return True
            return False
                
    def resume_task(self, task_id: str) -> bool:
        """Resume a paused task. Returns False if it was not paused"""
        with self.condition:
            if task_id in self._queue_dict:
                if self._queue_dict[task_id].state == ConversionState.PAUSED.value:
                    self._queue_dict[task_id].state = ConversionState.PROCESSING.value
                    self._queue_dict[task_id].updated_at = datetime.now()
                    self._logger.info(f"Task marcada como em processamento (resumed): {task_id}")
                    
                    self.job_resumed.emit(task_id)
                    self.broadcast_state()
                    return True
            return False
    
    def broadcast_state(self) -> None:
        """Emit current state summary to UI"""
        with self._lock:
            total = len(self._queue_dict)
            pending = sum(1 for item in self._queue_dict.values() if item.state == ConversionState.PENDING.value)
            queued = sum(1 for item in self._queue_dict.values() if item.state == ConversionState.QUEUED.value)
            processing = sum(1 for item in self._queue_dict.values() if item.state == ConversionState.PROCESSING.value)
            completed = sum(1 for item in self._queue_dict.values() if item.state == ConversionState.COMPLETED.value)
            failed = sum(1 for item in self._queue_dict.values() if item.state == ConversionState.FAILED.value)
            
            status = {
                'total': total,
                'pending': pending,
                'queued': queued,
                'processing': processing,
                'completed': completed,
                'failed': failed,
            }
            self.state_changed.emit(status)

    def get_queue_status(self) -> Dict:
        """Get current queue status summary (same counts as broadcast_state)"""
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

    # States whose output file is still to be written by FFmpeg
    _ACTIVE_STATES = (
        ConversionState.PENDING.value,
        ConversionState.QUEUED.value,
        ConversionState.PROCESSING.value,
        ConversionState.PAUSED.value,
    )

    def has_unfinished_tasks(self) -> bool:
        """True while a task is converting, paused or waiting in the queue"""
        with self._lock:
            return any(item.state in self._ACTIVE_STATES for item in self._queue_dict.values())

    def shutdown(self) -> int:
        """App closing: refuse new tasks and cancel every unfinished one.

        Cancelling goes through mark_cancelled, the same path as the queue's cancel button: the
        running worker kills its FFmpeg and deletes the partial file, and the history row is
        updated to "cancelled" instead of staying "processing". Returns how many were cancelled.
        """
        with self.condition:
            self._accepting = False
            unfinished = [
                task_id for task_id, item in self._queue_dict.items()
                if item.state in self._ACTIVE_STATES
            ]
        for task_id in unfinished:
            self.mark_cancelled(task_id)
        if unfinished:
            self._logger.info(f"Encerramento: {len(unfinished)} conversão(ões) cancelada(s)")
        return len(unfinished)

    def get_active_output_paths(self) -> Set[str]:
        """path_key() of the destinations promised to tasks that have not finished yet"""
        with self._lock:
            return {
                path_key(item.output_path)
                for item in self._queue_dict.values()
                if item.state in self._ACTIVE_STATES
            }
    
    # States a task never leaves
    _TERMINAL_STATES = (
        ConversionState.COMPLETED.value,
        ConversionState.FAILED.value,
        ConversionState.CANCELLED.value,
    )

    def clear_completed(self) -> int:
        """Remove finished items (completed, failed or cancelled) from the queue.

        Called by add_to_queue when the queue is full, so finished tasks never use up
        MAX_QUEUE_CAPACITY. Their history stays in the database.
        """
        with self._lock:
            completed_items = [
                task_id for task_id, item in self._queue_dict.items()
                if item.state in self._TERMINAL_STATES
            ]
            
            for task_id in completed_items:
                del self._queue_dict[task_id]
                if task_id in self._task_dict:
                    del self._task_dict[task_id]
            
            self.broadcast_state()
            return len(completed_items)
