"""Worker thread for conversion operations"""

from typing import Optional, Callable
from PySide6.QtCore import QRunnable, QObject, Signal, QMetaObject, Qt
import threading

from app.models.conversion_model import ConversionTask
from app.services.conversion_service import ConversionService
from app.services.logging_service import LoggingService


class WorkerSignals(QObject):
    """Signals for conversion worker"""

    progress_updated = Signal(str, float)  # task_id, progress percentage
    conversion_completed = Signal(str, bool, str)  # task_id, success, message
    conversion_failed = Signal(str, str)  # task_id, error message


class ConversionWorker(QRunnable):
    """Worker thread for video conversion"""

    def __init__(self, task: ConversionTask):
        """Initialize conversion worker"""
        super().__init__()

        self.task = task
        self.signals = WorkerSignals()
        self._conversion_service = ConversionService()
        self._logger = LoggingService.get_logger()

        self.cancel_event = threading.Event()
        self.pause_event = threading.Event()

    def run(self) -> None:
        """Run conversion process"""
        try:
            self._logger.info(
                f"Starting conversion: {self.task.task_id}"
            )

            def progress_callback(progress: float):
                self.signals.progress_updated.emit(
                    self.task.task_id,
                    progress,
                )

            # Pass cancel and pause events to the conversion service
            success, message = self._conversion_service.start_conversion(
                task=self.task,
                progress_callback=progress_callback,
                cancel_event=self.cancel_event,
                pause_event=self.pause_event,
            )

            if success:
                self._logger.info(
                    f"Conversion completed: {self.task.task_id}"
                )

                self.signals.conversion_completed.emit(
                    self.task.task_id,
                    True,
                    message,
                )
            else:
                self._logger.error(
                    f"Conversion failed: {message}"
                )

                self.signals.conversion_completed.emit(
                    self.task.task_id,
                    False,
                    message,
                )

        except Exception as e:
            error_msg = str(e)

            self._logger.error(
                f"Conversion error: {error_msg}"
            )

            self.signals.conversion_failed.emit(
                self.task.task_id,
                error_msg,
            )

        finally:
            # Cleanup to prevent memory leaks
            self.cancel_event = None
            self.pause_event = None

    def cancel(self) -> None:
        """Cancel conversion"""
        self._logger.info(
            f"Cancelling conversion: {self.task.task_id}"
        )

        if self.cancel_event is not None:
            self.cancel_event.set()

    def pause(self) -> None:
        """Pause conversion"""
        self._logger.info(
            f"Pausing conversion: {self.task.task_id}"
        )

        if self.pause_event is not None:
            self.pause_event.set()

    def resume(self) -> None:
        """Resume conversion"""
        self._logger.info(
            f"Resuming conversion: {self.task.task_id}"
        )

        if self.pause_event is not None:
            self.pause_event.clear()