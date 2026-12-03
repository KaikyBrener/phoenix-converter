"""Pause/resume wiring (state manager -> controller) and real FFmpeg suspension."""

import shutil
import subprocess
import sys
import threading
import time

import pytest

from app.services.ffmpeg_service import FFmpegService
from app.utils.constants import ConversionState


def _queue(controller, tmp_path):
    src = tmp_path / "v.mp4"
    src.write_bytes(b"x")
    return controller.create_and_queue_conversion(
        input_path=str(src), output_path=str(tmp_path / "o.mp4"), output_format="mp4"
    )


def test_cannot_pause_a_task_that_is_not_running(controller, tmp_path):
    task_id = _queue(controller, tmp_path)

    assert controller.pause_conversion(task_id) is False
    assert controller.resume_conversion(task_id) is False


def test_pause_and_resume_emit_signals_and_change_state(controller, fresh_state_manager, tmp_path):
    task_id = _queue(controller, tmp_path)
    fresh_state_manager.get_next_task()
    paused, resumed = [], []
    fresh_state_manager.job_paused.connect(paused.append)
    fresh_state_manager.job_resumed.connect(resumed.append)

    assert controller.pause_conversion(task_id) is True
    assert fresh_state_manager.get_queue_item(task_id).state == ConversionState.PAUSED.value
    assert controller.pause_conversion(task_id) is False  # already paused

    assert controller.resume_conversion(task_id) is True
    assert fresh_state_manager.get_queue_item(task_id).state == ConversionState.PROCESSING.value
    assert paused == [task_id] and resumed == [task_id]


def test_queue_worker_forwards_pause_and_resume_to_active_worker(qapp, fresh_state_manager):
    from app.workers.queue_worker import QueueWorker
    from app.models.conversion_model import ConversionTask

    class FakeWorker:
        def __init__(self):
            self.calls = []

        def pause(self):
            self.calls.append("pause")

        def resume(self):
            self.calls.append("resume")

    queue_worker = QueueWorker()
    task = ConversionTask(
        input_path="a.mp4", output_path="b.mp4", output_format="mp4", task_id="t-1"
    )
    fresh_state_manager.add_to_queue(task)
    fresh_state_manager.get_next_task()
    fake = FakeWorker()
    queue_worker._active_workers[task.task_id] = fake

    fresh_state_manager.mark_paused(task.task_id)
    fresh_state_manager.resume_task(task.task_id)

    assert fake.calls == ["pause", "resume"]


@pytest.mark.skipif(sys.platform == "win32", reason="uses a POSIX process state probe")
def test_watchdog_really_suspends_and_resumes_the_process(tmp_path):
    psutil = pytest.importorskip("psutil")
    process = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"])
    pause_event, cancel_event = threading.Event(), threading.Event()
    try:
        service = FFmpegService.__new__(FFmpegService)
        from app.services.logging_service import LoggingService
        service._logger = LoggingService.get_logger()
        service._create_watchdog(process, cancel_event, str(tmp_path / "out.mp4"), pause_event)

        pause_event.set()
        _wait_for(lambda: psutil.Process(process.pid).status() == psutil.STATUS_STOPPED)

        pause_event.clear()
        _wait_for(lambda: psutil.Process(process.pid).status() != psutil.STATUS_STOPPED)
    finally:
        process.kill()
        process.wait()


@pytest.mark.skipif(sys.platform == "win32", reason="uses a POSIX process state probe")
def test_cancel_while_paused_terminates_the_process(tmp_path):
    pytest.importorskip("psutil")
    process = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"])
    pause_event, cancel_event = threading.Event(), threading.Event()
    try:
        service = FFmpegService.__new__(FFmpegService)
        from app.services.logging_service import LoggingService
        service._logger = LoggingService.get_logger()
        service._create_watchdog(process, cancel_event, str(tmp_path / "out.mp4"), pause_event)

        pause_event.set()
        time.sleep(0.6)
        cancel_event.set()

        _wait_for(lambda: process.poll() is not None)
    finally:
        if process.poll() is None:
            process.kill()
        process.wait()


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="ffmpeg not installed")
def test_real_ffmpeg_conversion_can_be_paused_and_resumed(tmp_path):
    """End to end: a real encode, paused mid-way, finishes after resume."""
    src = tmp_path / "in.mp4"
    subprocess.run(
        ["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc2=size=1920x1080:rate=30",
         "-t", "40", "-c:v", "mpeg4", str(src)],
        check=True,
    )
    service = FFmpegService()
    out = tmp_path / "out.mp4"
    pause_event, cancel_event = threading.Event(), threading.Event()
    progress = []
    result = {}

    def run():
        result["value"] = service.convert(
            input_path=str(src), output_path=str(out),
            codec_video="libx264", codec_audio="aac", resolution="1280x720",
            progress_callback=progress.append,
            cancel_event=cancel_event, pause_event=pause_event,
        )

    thread = threading.Thread(target=run)
    thread.start()
    time.sleep(1.0)
    pause_event.set()
    time.sleep(1.0)
    assert thread.is_alive(), "conversion ended before it could be paused; make the input longer"
    frozen = len(progress)
    time.sleep(1.5)
    assert thread.is_alive()
    assert len(progress) == frozen, "progress kept advancing while paused"

    pause_event.clear()
    thread.join(timeout=60)
    assert not thread.is_alive()
    assert result["value"][0] is True
    assert out.exists()


def _wait_for(predicate, timeout=5.0):
    deadline = time.time() + timeout
    while time.time() < deadline:
        if predicate():
            return
        time.sleep(0.05)
    raise AssertionError("condition not reached in time")
