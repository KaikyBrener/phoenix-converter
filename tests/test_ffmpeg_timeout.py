"""A stuck FFmpeg must be stopped, and a failed/cancelled run must leave no partial file (F08)."""

import sys
import threading
import time

import pytest

from app.services import ffmpeg_service as module
from app.services.ffmpeg_service import FFmpegService
from app.services.logging_service import LoggingService


def _service():
    service = object.__new__(FFmpegService)  # not the singleton: it is shared by other tests
    service._logger = LoggingService.get_logger()
    return service


def _python(code):
    """A stand-in for FFmpeg: any program that writes to stderr (or not) like it does."""
    return [sys.executable, "-c", code]


HANGS_SILENTLY = "import time; time.sleep(60)"


@pytest.fixture
def short_stall_timeout(monkeypatch):
    monkeypatch.setattr(module, "FFMPEG_STALL_TIMEOUT", 1.0)


def test_ffmpeg_without_output_is_killed_by_the_stall_timeout(tmp_path, short_stall_timeout):
    started = time.monotonic()

    ok, message = _service()._run_ffmpeg_with_progress(
        _python(HANGS_SILENTLY), 60.0, str(tmp_path / "out.mp4"))

    assert ok is False and "timeout" in message
    assert time.monotonic() - started < 10, "the timeout must act while FFmpeg is still running"


def test_ffmpeg_that_keeps_reporting_progress_is_not_killed(tmp_path, short_stall_timeout):
    progress_for_3s = ("import sys, time\n"
                       "for i in range(15):\n"
                       "    sys.stderr.write(f'frame={i} time=00:00:0{i % 10}.00\\n'); sys.stderr.flush()\n"
                       "    time.sleep(0.2)\n")

    ok, message = _service()._run_ffmpeg_with_progress(
        _python(progress_for_3s), 10.0, str(tmp_path / "out.mp4"))

    assert ok is True, message


def test_a_paused_conversion_does_not_time_out(tmp_path, short_stall_timeout):
    pause_event, cancel_event = threading.Event(), threading.Event()
    pause_event.set()
    result = {}

    def run():
        result["value"] = _service()._run_ffmpeg_with_progress(
            _python(HANGS_SILENTLY), 60.0, str(tmp_path / "out.mp4"),
            cancel_event=cancel_event, pause_event=pause_event)

    thread = threading.Thread(target=run)
    thread.start()
    time.sleep(2.5)
    assert thread.is_alive(), "paused for longer than the timeout: must not be killed"
    cancel_event.set()
    thread.join(timeout=10)
    assert result["value"] == (False, "Conversão cancelada pelo usuário")


def _convert_with(tmp_path, program, **kwargs):
    """convert() with the FFmpeg command replaced by ``program`` (which receives the output path)"""
    service = _service()
    service.get_media_info = lambda _path: {}
    service._build_encode_command = lambda _in, out, *a, **k: _python(program) + [out]
    src = tmp_path / "in.mp4"
    src.write_bytes(b"x")
    out = tmp_path / "out.mp4"
    return service.convert(str(src), str(out), **kwargs), out


WRITES_HALF_THEN_HANGS = ("import sys, time\n"
                          "open(sys.argv[1], 'wb').write(b'half')\n"
                          "time.sleep(60)\n")


def test_timed_out_conversion_removes_its_partial_output(tmp_path, short_stall_timeout):
    (ok, message), out = _convert_with(tmp_path, WRITES_HALF_THEN_HANGS)

    assert ok is False and "timeout" in message
    assert not out.exists()


def test_cancelled_conversion_removes_its_partial_output(tmp_path):
    cancel_event = threading.Event()
    threading.Timer(1.0, cancel_event.set).start()

    (ok, message), out = _convert_with(tmp_path, WRITES_HALF_THEN_HANGS, cancel_event=cancel_event)

    assert ok is False and "cancelada" in message
    assert not out.exists()
