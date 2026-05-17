"""Controller for conversion operations"""

from typing import Optional, Callable
from PySide6.QtCore import QObject, Signal

from app.models.conversion_model import ConversionTask
from app.services.conversion_service import ConversionService
from app.services.queue_service import QueueService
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
        self._queue_service = QueueService()
        self._db_manager = DatabaseManager()
        self._conversion_repo = ConversionRepository(self._db_manager.get_connection())
        self._logger = LoggingService.get_logger()
    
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
            queue_item = self._queue_service.add_to_queue(task)
            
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
            self._conversion_repo.insert(history)
            
            self._logger.info(f"Conversion queued: {task.task_id}")
            return task.task_id
        
        except ConversionException as e:
            self._logger.error(f"Error creating conversion: {e}")
            raise
    
    def get_conversion_status(self, task_id: str) -> dict:
        """Get conversion status"""
        queue_items = self._queue_service.get_all_items()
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
            self._queue_service.mark_failed(task_id, "Cancelado pelo usuário")
            self._logger.info(f"Conversion cancelled: {task_id}")
            return True
        except Exception as e:
            self._logger.error(f"Error cancelling conversion: {e}")
            return False
    
    def get_queue_status(self) -> dict:
        """Get queue status"""
        return self._queue_service.get_queue_status()
