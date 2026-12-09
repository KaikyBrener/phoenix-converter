"""Scheduler thread for queue management"""

from PySide6.QtCore import QObject, QThreadPool
import threading

from app.services.state_manager import ConversionStateManager
from app.services.logging_service import LoggingService
from app.utils.constants import MAX_CONCURRENT_CONVERSIONS
from app.workers.conversion_worker import ConversionWorker
from app.services.ffmpeg_service import is_permanent_failure


class QueueWorker(QObject):
    """Reactive scheduler that orchestrates QThreadPool for concurrent tasks"""
    
    def __init__(self):
        """Initialize queue scheduler"""
        super().__init__()
        self._state_manager = ConversionStateManager()
        self._logger = LoggingService.get_logger()
        
        self._thread_pool = QThreadPool.globalInstance()
        self._thread_pool.setMaxThreadCount(MAX_CONCURRENT_CONVERSIONS)
        
        self._active_workers = {}
        self._scheduler_thread = None
        self._is_running = False
        
        # Connect to state manager signals for active task control
        self._state_manager.job_canceled.connect(self.cancel_task)
        self._state_manager.job_paused.connect(self.pause_task)
        self._state_manager.job_resumed.connect(self.resume_task)
        
    def start(self) -> None:
        """Start the reactive scheduler"""
        if self._is_running:
            return
            
        self._is_running = True
        self._scheduler_thread = threading.Thread(target=self._scheduler_loop, daemon=True)
        self._scheduler_thread.start()
        self._logger.info("Reactive scheduler started")
        
    def stop(self, timeout_ms: int = 10000) -> bool:
        """Stop the scheduler and wait for the running workers.

        Cancel the tasks first (ConversionStateManager.shutdown): a worker only returns when its
        FFmpeg has ended. Returns False if the workers were still running after ``timeout_ms``.
        """
        # Under the lock: the scheduler checks the flag under it before waiting, so this
        # wake-up cannot be lost (it used to be, leaving the thread waiting forever)
        with self._state_manager.condition:
            self._is_running = False
            self._state_manager.condition.notify_all()

        if self._scheduler_thread is not None:
            self._scheduler_thread.join(timeout_ms / 1000)
        finished = self._thread_pool.waitForDone(timeout_ms)
        if finished:
            self._logger.info("Reactive scheduler stopped")
        else:
            self._logger.warning("Workers ainda em execução após o tempo limite do encerramento")
        return finished
        
    def cancel_task(self, task_id: str) -> None:
        """Cancel an active task"""
        if task_id in self._active_workers:
            self._active_workers[task_id].cancel()
            
    def pause_task(self, task_id: str) -> None:
        """Pause an active task"""
        if task_id in self._active_workers:
            self._active_workers[task_id].pause()
            
    def resume_task(self, task_id: str) -> None:
        """Resume a paused task"""
        if task_id in self._active_workers:
            self._active_workers[task_id].resume()
            
    def _scheduler_loop(self) -> None:
        """Background loop that waits for notifications from StateManager"""
        while self._is_running:
            with self._state_manager.condition:
                if not self._is_running:
                    break
                # Wait until notified (by add_to_queue, mark_completed, etc.)
                self._state_manager.condition.wait()
                
                if not self._is_running:
                    break
                    
                # Clean up finished workers from our dictionary
                self._clean_finished_workers()
                
                # Check if we can start more tasks
                active_count = len(self._active_workers)
                while active_count < self._thread_pool.maxThreadCount():
                    next_item = self._state_manager.get_next_task()
                    if next_item:
                        self._start_task(next_item)
                        active_count += 1
                    else:
                        break

    def _clean_finished_workers(self):
        """Clean up active workers dict based on state manager"""
        active_ids = list(self._active_workers.keys())
        for tid in active_ids:
            item = self._state_manager.get_queue_item(tid)
            if not item or item.state in ['completed', 'failed', 'cancelled']:
                del self._active_workers[tid]

    def _start_task(self, queue_item) -> None:
        """Start a task in the thread pool"""
        task = self._state_manager.get_task(queue_item.task_id)
        if not task:
            self._state_manager.mark_failed(queue_item.task_id, "Tarefa não encontrada")
            return
            
        worker = ConversionWorker(task)
        
        # Connect signals purely to report to the state manager
        worker.signals.progress_updated.connect(self._state_manager.update_progress)
        
        # Internal callbacks to handle completion within worker scope
        worker.signals.conversion_completed.connect(self._on_worker_completed)
        worker.signals.conversion_failed.connect(self._on_worker_failed)
        
        self._active_workers[queue_item.task_id] = worker
        
        # Dispatch to QThreadPool
        self._thread_pool.start(worker)
        
    def _on_worker_completed(self, task_id: str, success: bool, message: str):
        if success:
            self._state_manager.mark_completed(task_id)
        else:
            # Timeout, full disk, existing output...: a retry would only fail the same way
            self._state_manager.mark_failed(task_id, message,
                                            force_fail=is_permanent_failure(message))
            
    def _on_worker_failed(self, task_id: str, message: str):
        self._state_manager.mark_failed(task_id, message, force_fail=is_permanent_failure(message))
