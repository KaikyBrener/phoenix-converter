"""Tests for QueueService: fila, cancelamento, pausa/retomada, retry."""

import pytest

from app.services.queue_service import QueueService
from app.models.conversion_model import ConversionTask
from app.utils.constants import ConversionState


@pytest.fixture
def queue_service():
    """Fresh QueueService instance per test.

    QueueService is a singleton (__new__ returns a shared instance), so we
    reset its internal state manually instead of trying to bypass the
    singleton, to keep tests isolated from each other.
    """
    svc = QueueService()
    with svc._lock:
        svc._queue = type(svc._queue)()
        svc._queue_dict.clear()
        svc._task_dict.clear()
    return svc


def _make_task(idx: int = 0) -> ConversionTask:
    return ConversionTask(
        input_path=f"/tmp/input_{idx}.mp4",
        output_path=f"/tmp/output_{idx}.mp4",
        output_format="mp4",
        task_id=f"task-{idx}",
    )


class TestQueueBasics:
    def test_add_to_queue(self, queue_service):
        task = _make_task(1)
        item = queue_service.add_to_queue(task)
        assert item.task_id == "task-1"
        assert item.state == ConversionState.QUEUED.value
        assert queue_service.get_task("task-1") is task

    def test_get_next_task_marks_processing(self, queue_service):
        queue_service.add_to_queue(_make_task(1))
        next_item = queue_service.get_next_task()
        assert next_item is not None
        assert next_item.task_id == "task-1"
        assert next_item.state == ConversionState.PROCESSING.value
        assert next_item.started_at is not None

    def test_get_next_task_empty_queue_returns_none(self, queue_service):
        assert queue_service.get_next_task() is None

    def test_priority_ordering(self, queue_service):
        low = _make_task(1)
        high = _make_task(2)
        queue_service.add_to_queue(low, priority=5)
        queue_service.add_to_queue(high, priority=1)  # lower number = higher priority
        first = queue_service.get_next_task()
        assert first.task_id == "task-2"

    def test_queue_status_counts(self, queue_service):
        queue_service.add_to_queue(_make_task(1))
        queue_service.add_to_queue(_make_task(2))
        queue_service.get_next_task()  # task-1 -> processing
        status = queue_service.get_queue_status()
        assert status["total"] == 2
        assert status["processing"] == 1
        assert status["queued"] == 1


class TestCancellation:
    def test_mark_cancelled(self, queue_service):
        queue_service.add_to_queue(_make_task(1))
        queue_service.mark_cancelled("task-1")
        item = queue_service._queue_dict["task-1"]
        assert item.state == ConversionState.CANCELLED.value

    def test_mark_cancelled_unknown_task_is_noop(self, queue_service):
        # Should not raise for a task_id that was never queued.
        queue_service.mark_cancelled("does-not-exist")


class TestPauseResume:
    def test_pause_then_resume(self, queue_service):
        queue_service.add_to_queue(_make_task(1))
        queue_service.mark_paused("task-1")
        assert queue_service._queue_dict["task-1"].state == ConversionState.PAUSED.value

        queue_service.resume_task("task-1")
        assert queue_service._queue_dict["task-1"].state == ConversionState.PROCESSING.value

    def test_resume_noop_if_not_paused(self, queue_service):
        queue_service.add_to_queue(_make_task(1))
        # Never paused -> still QUEUED; resume_task should not force PROCESSING.
        queue_service.resume_task("task-1")
        assert queue_service._queue_dict["task-1"].state == ConversionState.QUEUED.value


class TestFailureAndRetry:
    def test_mark_failed_requeues_under_retry_limit(self, queue_service):
        queue_service.add_to_queue(_make_task(1))
        item = queue_service._queue_dict["task-1"]
        item.max_retries = 3
        queue_service.mark_failed("task-1", "erro simulado")
        assert item.state == ConversionState.QUEUED.value
        assert item.retry_count == 1
        assert item.error_message == "erro simulado"

    def test_mark_failed_terminal_after_max_retries(self, queue_service):
        queue_service.add_to_queue(_make_task(1))
        item = queue_service._queue_dict["task-1"]
        item.max_retries = 0
        queue_service.mark_failed("task-1", "erro simulado")
        assert item.state == ConversionState.FAILED.value

    def test_mark_completed(self, queue_service):
        queue_service.add_to_queue(_make_task(1))
        queue_service.mark_completed("task-1")
        item = queue_service._queue_dict["task-1"]
        assert item.state == ConversionState.COMPLETED.value
        assert item.completed_at is not None
