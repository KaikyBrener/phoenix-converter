"""Closing the app must stop the queue cleanly (audit F02)."""

import shutil
import subprocess
import time

import psutil
import pytest

from app.utils.constants import ConversionState


def _queue(controller, tmp_path, name):
    src = tmp_path / f"{name}.mp4"
    src.write_bytes(b"x")
    return controller.create_and_queue_conversion(
        input_path=str(src), output_path=str(tmp_path / f"{name}_out.mp4"), output_format="mp4"
    )


def _wait_for(predicate, timeout=20.0):
    deadline = time.time() + timeout
    while time.time() < deadline:
        if predicate():
            return True
        time.sleep(0.1)
    return False


def _ffmpeg_children():
    return [p for p in psutil.Process().children(recursive=True)
            if "ffmpeg" in p.name().lower() and p.status() != psutil.STATUS_ZOMBIE]


def test_shutdown_cancels_unfinished_tasks_and_refuses_new_ones(
    controller, fresh_state_manager, tmp_path
):
    done = _queue(controller, tmp_path, "done")
    fresh_state_manager.get_next_task()
    (tmp_path / "done_out.mp4").write_bytes(b"y")
    fresh_state_manager.mark_completed(done)
    running = _queue(controller, tmp_path, "running")
    fresh_state_manager.get_next_task()
    paused = _queue(controller, tmp_path, "paused")
    fresh_state_manager.get_next_task()
    fresh_state_manager.mark_paused(paused)
    waiting = _queue(controller, tmp_path, "waiting")
    assert fresh_state_manager.has_unfinished_tasks()

    assert fresh_state_manager.shutdown() == 3

    states = {tid: fresh_state_manager.get_queue_item(tid).state
              for tid in (done, running, paused, waiting)}
    assert states == {done: "completed", running: "cancelled", paused: "cancelled",
                      waiting: "cancelled"}
    assert not fresh_state_manager.has_unfinished_tasks()
    history = {row.output_path: row.state for row in controller._conversion_repo.get_all()}
    assert ConversionState.PROCESSING.value not in history.values()
    with pytest.raises(Exception):
        _queue(controller, tmp_path, "late")


def test_queue_worker_stop_ends_the_scheduler_thread(qapp, fresh_state_manager):
    from app.workers.queue_worker import QueueWorker

    worker = QueueWorker()
    worker.start()
    # stop() right after start() used to lose the wake-up and leave the thread waiting forever
    assert worker.stop(timeout_ms=2000) is True
    assert not worker._scheduler_thread.is_alive()


@pytest.fixture
def window(qapp, fresh_state_manager):
    from app.ui.main_window import MainWindow

    win = MainWindow()
    yield win
    win.shutdown()


def test_closing_without_work_does_not_ask(window, monkeypatch):
    monkeypatch.setattr("app.ui.main_window.QMessageBox.question",
                        lambda *a, **k: pytest.fail("nothing to cancel: must not ask"))
    window.show()
    assert window.close() is True


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="ffmpeg not installed")
def test_closing_during_a_conversion_asks_then_cancels_and_kills_ffmpeg(
    window, fresh_state_manager, tmp_path, monkeypatch
):
    from PySide6.QtWidgets import QMessageBox

    src = tmp_path / "long.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc2=size=1920x1080:rate=30",
                    "-t", "60", "-c:v", "mpeg4", "-q:v", "31", str(src)], check=True)
    out = tmp_path / "long_out.mp4"
    controller = window.conversion_page._conversion_controller
    task_id = controller.create_and_queue_conversion(
        input_path=str(src), output_path=str(out), output_format="mp4",
        resolution="1280x720", gpu_enabled=False,
    )
    assert _wait_for(lambda: _ffmpeg_children() and out.exists()), "FFmpeg did not start"
    window.show()

    # "No": the window stays and the conversion keeps going
    monkeypatch.setattr("app.ui.main_window.QMessageBox.question",
                        lambda *a, **k: QMessageBox.No)
    assert window.close() is False
    assert fresh_state_manager.get_queue_item(task_id).state == "processing"

    asked = []
    monkeypatch.setattr("app.ui.main_window.QMessageBox.question",
                        lambda *a, **k: asked.append(a) or QMessageBox.Yes)
    assert window.close() is True

    assert len(asked) == 1
    assert _ffmpeg_children() == []
    assert fresh_state_manager.get_queue_item(task_id).state == "cancelled"
    assert controller._conversion_repo.get_all()[0].state == ConversionState.CANCELLED.value
    assert not out.exists(), "the partial output must be deleted"
