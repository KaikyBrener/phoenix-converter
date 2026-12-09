"""Failures another attempt cannot fix must fail at once; disk space follows the input (F12)."""

import sys
from collections import namedtuple

import pytest

from app.services.ffmpeg_service import (
    DISK_FULL_MESSAGE,
    STALL_TIMEOUT_MESSAGE,
    FFmpegService,
    is_permanent_failure,
)
from app.services.logging_service import LoggingService

GB = 1024 ** 3


def _service():
    service = object.__new__(FFmpegService)  # not the singleton: it is shared by other tests
    service._logger = LoggingService.get_logger()
    return service


@pytest.mark.parametrize("message, permanent", [
    (f"{STALL_TIMEOUT_MESSAGE}: FFmpeg ficou 300s sem progresso", True),
    (f"{DISK_FULL_MESSAGE}: D:/saida/video.mp4", True),
    ("Arquivo de saída já existe e não será sobrescrito: x.mp4", True),
    ("Arquivo de entrada não encontrado: x.dav", True),
    ("Erro no FFmpeg: CORRUPTION_DETECTED|Invalid data found", False),
    ("Erro no FFmpeg: Conversion failed!", False),
    (None, False),
])
def test_permanent_failures_are_recognised(message, permanent):
    assert is_permanent_failure(message) is permanent


@pytest.mark.parametrize("name", ["video.mp4", "camera.dav"])
def test_no_fallback_runs_after_a_timeout(tmp_path, name):
    service = _service()
    service.get_media_info = lambda _path: {}
    calls = []
    service._run_ffmpeg_with_progress = lambda cmd, *a, **k: (
        calls.append(cmd), (False, f"{STALL_TIMEOUT_MESSAGE}: FFmpeg ficou 300s sem progresso"))[1]
    src = tmp_path / name
    src.write_bytes(b"x")

    ok, message = service.convert(str(src), str(tmp_path / "out.mp4"),
                                  gpu_acceleration={"vcodec": "h264_nvenc"})

    assert ok is False and STALL_TIMEOUT_MESSAGE in message
    assert len(calls) == 1, "GPU->CPU and DAV fallbacks would wait for the stuck input again"


def test_full_disk_is_reported_as_such(tmp_path):
    no_space = ("import sys\n"
                "sys.stderr.write('Error writing trailer: No space left on device\\n')\n"
                "sys.exit(1)\n")

    ok, message = _service()._run_ffmpeg_with_progress(
        [sys.executable, "-c", no_space], 10.0, str(tmp_path / "out.mp4"))

    assert ok is False and message.startswith(DISK_FULL_MESSAGE)


def _queued_task(controller, tmp_path):
    src = tmp_path / "video.mp4"
    src.write_bytes(b"x")
    return controller.create_and_queue_conversion(
        input_path=str(src), output_path=str(tmp_path / "out.mp4"), output_format="mp4")


def test_queue_does_not_retry_a_permanent_failure(qapp, controller, fresh_state_manager, tmp_path):
    from app.workers.queue_worker import QueueWorker

    worker = QueueWorker()
    task_id = _queued_task(controller, tmp_path)
    fresh_state_manager.get_next_task()

    worker._on_worker_completed(task_id, False, f"{DISK_FULL_MESSAGE}: out.mp4")

    item = fresh_state_manager.get_queue_item(task_id)
    assert item.state == "failed" and item.retry_count == 0


def test_queue_still_retries_other_failures(qapp, controller, fresh_state_manager, tmp_path):
    from app.workers.queue_worker import QueueWorker

    worker = QueueWorker()
    task_id = _queued_task(controller, tmp_path)
    fresh_state_manager.get_next_task()

    worker._on_worker_completed(task_id, False, "Erro no FFmpeg: Conversion failed!")

    item = fresh_state_manager.get_queue_item(task_id)
    assert item.state == "queued" and item.retry_count == 1


def _pretend_size(monkeypatch, path, size):
    """A 10 GB file without writing one (on NTFS, truncate() really reserves the space)"""
    import os
    real = os.path.getsize
    monkeypatch.setattr("os.path.getsize", lambda p: size if str(p) == str(path) else real(p))


def test_required_space_is_2_gb_or_the_input_size_plus_10_percent(tmp_path, monkeypatch):
    from app.services.conversion_service import required_disk_gb

    small = tmp_path / "small.dav"
    small.write_bytes(b"x")
    big = tmp_path / "big.dav"
    big.write_bytes(b"x")
    _pretend_size(monkeypatch, big, 10 * GB)

    assert required_disk_gb(str(small)) == 2.0
    assert required_disk_gb(str(big)) == 11.0
    assert required_disk_gb(str(tmp_path / "missing.dav")) == 2.0


def test_big_input_is_refused_when_its_copy_does_not_fit(qapp, controller, tmp_path, monkeypatch):
    from app.utils.exceptions import ConversionException, DiskSpaceException

    Usage = namedtuple("Usage", "total used free")
    monkeypatch.setattr("shutil.disk_usage", lambda _path: Usage(100 * GB, 95 * GB, 5 * GB))
    src = tmp_path / "big.dav"
    src.write_bytes(b"x")
    _pretend_size(monkeypatch, src, 10 * GB)

    with pytest.raises((ConversionException, DiskSpaceException)):
        controller.create_and_queue_conversion(
            input_path=str(src), output_path=str(tmp_path / "out.mp4"), output_format="mp4")
