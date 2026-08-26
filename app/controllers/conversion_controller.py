"""Controller for conversion operations"""

from typing import Dict, Optional, Callable
from datetime import datetime
from pathlib import Path
from PySide6.QtCore import QObject, Signal

from app.models.conversion_model import ConversionTask
from app.services.conversion_service import ConversionService
from app.services.state_manager import ConversionStateManager
from app.repositories.conversion_repository import ConversionRepository
from app.database.database_manager import DatabaseManager
from app.utils.exceptions import ConversionException
from app.services.logging_service import LoggingService


class ConversionController(QObject):
    """Controller for conversion operations"""
    
    # Signals
    conversion_started = Signal(str)  # task_id
    conversion_progress = Signal(str, float)  # task_id, progress
    conversion_completed = Signal(str, bool, str)  # task_id, success, message
    
    def __init__(self):
        """Initialize conversion controller"""
        super().__init__()
        self._conversion_service = ConversionService()
        self._state_manager = ConversionStateManager()
        self._db_manager = DatabaseManager()
        self._conversion_repo = ConversionRepository(self._db_manager.get_connection())
        self._logger = LoggingService.get_logger()
        
        # Maps task_id -> history record id, so the queue/worker completion
        # signals (which only carry task_id) can be persisted back to the
        # right row in the conversions history table.
        self._history_ids: Dict[str, int] = {}
        self._state_manager.job_completed.connect(self._on_job_completed)
        self._state_manager.job_failed.connect(self._on_job_failed)
    
    def create_and_queue_conversion(
        self,
        input_path: str,
        output_path: str,
        output_format: str,
        **kwargs
    ) -> str:
        """Create and queue conversion task"""
        try:
            # Create task
            task = self._conversion_service.create_conversion_task(
                input_path=input_path,
                output_path=output_path,
                output_format=output_format,
                **kwargs
            )
            
            # Add to queue
            queue_item = self._state_manager.add_to_queue(task)
            
            # Save to history
            from app.models.conversion_model import ConversionHistory
            history = ConversionHistory(
                input_path=task.input_path,
                output_path=task.output_path,
                output_format=task.output_format,
                video_codec=task.video_codec,
                audio_codec=task.audio_codec,
                bitrate_video=task.bitrate_video,
                bitrate_audio=task.bitrate_audio,
                fps=task.fps,
                resolution=task.resolution,
                state="queued"
            )
            record_id = self._conversion_repo.insert(history)
            self._history_ids[task.task_id] = record_id
            
            self._logger.info(f"Conversion queued: {task.task_id}")
            return task.task_id
        
        except ConversionException as e:
            self._logger.error(f"Error creating conversion: {e}")
            raise
    
    def _on_job_completed(self, task_id: str, output_path: str) -> None:
        """Persist final 'completed' state to the history table"""
        self._update_history_record(task_id, state="completed", output_path=output_path)
    
    def _on_job_failed(self, task_id: str, error_message: str) -> None:
        """Persist final 'failed' state to the history table"""
        self._update_history_record(task_id, state="failed", error_message=error_message)
    
    def _update_history_record(
        self,
        task_id: str,
        state: str,
        output_path: Optional[str] = None,
        error_message: Optional[str] = None,
    ) -> None:
        """Update the history row for a task once its conversion finishes"""
        record_id = self._history_ids.get(task_id)
        if record_id is None:
            return
        try:
            history = self._conversion_repo.get_by_id(record_id)
            if not history:
                return
            
            history.state = state
            history.progress = 100.0 if state == "completed" else history.progress
            history.end_time = datetime.now()
            history.error_message = error_message
            
            if state == "completed" and output_path:
                try:
                    history.file_size_output = Path(output_path).stat().st_size
                except OSError:
                    pass
            
            self._conversion_repo.update(history)
            self._history_ids.pop(task_id, None)
        except Exception as e:
            self._logger.error(f"Error updating history for task {task_id}: {e}")
    
    def get_conversion_status(self, task_id: str) -> dict:
        """Get conversion status"""
        queue_items = self._state_manager.get_all_items()
        for item in queue_items:
            if item.task_id == task_id:
                return {
                    'task_id': item.task_id,
                    'state': item.state,
                    'progress': 0.0,
                    'error': item.error_message,
                }
        return {}
    
    def cancel_conversion(self, task_id: str) -> bool:
        """Cancel ongoing conversion"""
        try:
            self._state_manager.mark_cancelled(task_id)
            self._logger.info(f"Conversion cancelled: {task_id}")
            return True
        except Exception as e:
            self._logger.error(f"Error cancelling conversion: {e}")
            return False
    
    def get_queue_status(self) -> dict:
        """Get queue status"""
        return self._state_manager.get_queue_status()
