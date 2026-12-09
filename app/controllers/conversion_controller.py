"""Controller for conversion operations"""

import os
from datetime import datetime
from typing import Dict, Optional, Callable
from PySide6.QtCore import QObject, Signal

from app.models.conversion_model import ConversionHistory, ConversionTask
from app.utils.constants import ConversionState
from app.services.conversion_service import ConversionService
from app.services.state_manager import ConversionStateManager
from app.repositories.conversion_repository import ConversionRepository
from app.database.database_manager import DatabaseManager
from app.utils.exceptions import ConversionException
from app.utils.file_utils import path_key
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

        # task_id -> ConversionHistory (the row persisted for that task)
        self._history: Dict[str, ConversionHistory] = {}

        # Keep the persisted history in sync with the real task lifecycle
        self._state_manager.job_started.connect(self._on_job_started)
        self._state_manager.job_completed.connect(self._on_job_completed)
        self._state_manager.job_failed.connect(self._on_job_failed)
        self._state_manager.job_canceled.connect(self._on_job_canceled)
    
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

            # The file of a queued task does not exist yet, so the disk check of the
            # validator cannot see it: two tasks must never write the same destination
            if path_key(task.output_path) in self._state_manager.get_active_output_paths():
                raise ConversionException(
                    f"Outra conversão na fila já vai gravar em: {task.output_path}"
                )

            # Save to history first, so the lifecycle signals emitted as soon as the
            # task is queued always find the row to update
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
                state=ConversionState.QUEUED.value,
                file_size_input=self._file_size(task.input_path),
            )
            history.id = self._conversion_repo.insert(history)
            self._history[task.task_id] = history

            try:
                self._state_manager.add_to_queue(task)
            except Exception:
                # Never leave a "queued" row behind for a task that was not queued
                self._update_history(
                    task.task_id,
                    state=ConversionState.FAILED.value,
                    end_time=datetime.now(),
                    error_message="Não foi possível enfileirar a tarefa",
                )
                self._history.pop(task.task_id, None)
                raise
            
            self._logger.info(f"Conversion queued: {task.task_id}")
            return task.task_id
        
        except ConversionException as e:
            self._logger.error(f"Error creating conversion: {e}")
            raise
    
    @staticmethod
    def _file_size(path: str) -> Optional[int]:
        try:
            return os.path.getsize(path)
        except OSError:
            return None

    def _update_history(self, task_id: str, **changes) -> None:
        """Apply changes to the persisted history row of a task"""
        history = self._history.get(task_id)
        if history is None:
            return
        for name, value in changes.items():
            setattr(history, name, value)
        try:
            self._conversion_repo.update(history)
        except Exception as e:
            self._logger.error(f"Error updating conversion history {task_id}: {e}")

    def _on_job_started(self, task_id: str) -> None:
        self._update_history(
            task_id,
            state=ConversionState.PROCESSING.value,
            start_time=datetime.now(),
            error_message=None,
        )

    def _on_job_completed(self, task_id: str, output_path: str) -> None:
        self._update_history(
            task_id,
            state=ConversionState.COMPLETED.value,
            progress=100.0,
            end_time=datetime.now(),
            file_size_output=self._file_size(output_path),
            error_message=None,
        )
        self._history.pop(task_id, None)

    def _on_job_failed(self, task_id: str, error_message: str) -> None:
        self._update_history(
            task_id,
            state=ConversionState.FAILED.value,
            end_time=datetime.now(),
            error_message=error_message,
        )
        self._history.pop(task_id, None)

    def _on_job_canceled(self, task_id: str) -> None:
        self._update_history(
            task_id,
            state=ConversionState.CANCELLED.value,
            end_time=datetime.now(),
        )
        self._history.pop(task_id, None)

    def get_conversion_status(self, task_id: str) -> dict:
        """Get conversion status"""
        queue_items = self._state_manager.get_all_items()
        for item in queue_items:
            if item.task_id == task_id:
                return {
                    'task_id': item.task_id,
                    'state': item.state,
                    'progress': item.progress,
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
    
    def pause_conversion(self, task_id: str) -> bool:
        """Pause a running conversion. False if it is not running"""
        return self._state_manager.mark_paused(task_id)

    def resume_conversion(self, task_id: str) -> bool:
        """Resume a paused conversion. False if it is not paused"""
        return self._state_manager.resume_task(task_id)

    def get_active_output_paths(self) -> set:
        """path_key() of destinations reserved by unfinished tasks (see reserve_output_path)"""
        return self._state_manager.get_active_output_paths()

    def get_queue_status(self) -> dict:
        """Get queue status"""
        return self._state_manager.get_queue_status()
