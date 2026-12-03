"""DAV (DVR) -> MP4 must remux instead of re-encoding whenever possible."""

import json
import shutil
import subprocess

import pytest

from app.services.ffmpeg_service import FFmpegService

pytestmark = pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="ffmpeg not installed")


def _gen(path, *extra, seconds=5):
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=size=640x360:rate=25",
         "-f", "lavfi", "-i", "sine=frequency=440", "-t", str(seconds), *extra, str(path)],
        check=True,
    )


def _probe(path):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)],
        capture_output=True, text=True, check=True,
    ).stdout
    return json.loads(out)


def _codecs(path):
    return {s["codec_type"]: s["codec_name"] for s in _probe(path)["streams"]}


@pytest.fixture
def service(monkeypatch):
    svc = FFmpegService()
    commands = []
    original = svc._run_ffmpeg_with_progress

    def spy(cmd, *args, **kwargs):
        commands.append(cmd)
        return original(cmd, *args, **kwargs)

    monkeypatch.setattr(svc, "_run_ffmpeg_with_progress", spy)
    svc.commands = commands
    return svc


def _is_copy(cmd):
    return "copy" in cmd and cmd[cmd.index("-c:v") + 1] == "copy"


def test_raw_h264_without_timestamps_is_remuxed(tmp_path, service):
    """Streams with no timestamps (start_time N/A) used to force a full re-encode."""
    src = tmp_path / "cam.dav"
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=size=640x360:rate=25",
         "-t", "5", "-c:v", "libx264", "-f", "h264", str(src)],
        check=True,
    )
    out = tmp_path / "out.mp4"

    ok, msg = service.convert(str(src), str(out), codec_video="h264", codec_audio="aac")

    assert ok, msg
    assert len(service.commands) == 1 and _is_copy(service.commands[0])
    assert _codecs(out)["video"] == "h264"
    assert abs(float(_probe(out)["format"]["duration"]) - 5) < 0.5


def test_g711_audio_is_transcoded_but_video_is_copied(tmp_path, service):
    src = tmp_path / "cam.dav"
    _gen(src, "-c:v", "libx264", "-c:a", "pcm_alaw", "-f", "matroska")
    out = tmp_path / "out.mp4"

    ok, msg = service.convert(str(src), str(out), codec_video="h264", codec_audio="aac")

    assert ok, msg
    cmd = service.commands[0]
    assert _is_copy(cmd) and cmd[cmd.index("-c:a") + 1] == "aac"
    assert _codecs(out) == {"video": "h264", "audio": "aac"}


def test_hevc_dav_is_copied_even_though_target_codec_is_h264(tmp_path, service):
    src = tmp_path / "cam.dav"
    _gen(src, "-c:v", "libx265", "-x265-params", "log-level=none", "-c:a", "aac", "-f", "matroska")
    out = tmp_path / "out.mp4"

    ok, msg = service.convert(str(src), str(out), codec_video="h264", codec_audio="aac")

    assert ok, msg
    assert _is_copy(service.commands[0])
    assert _codecs(out)["video"] == "hevc"


def test_codec_that_mp4_cannot_remux_is_reencoded(tmp_path, service):
    src = tmp_path / "cam.dav"
    _gen(src, "-c:v", "mpeg4", "-c:a", "pcm_alaw", "-f", "matroska")
    out = tmp_path / "out.mp4"

    ok, msg = service.convert(str(src), str(out), codec_video="h264", codec_audio="aac")

    assert ok, msg
    assert not _is_copy(service.commands[0])
    assert _codecs(out)["video"] == "h264"


def test_changing_resolution_forces_reencode(tmp_path, service):
    src = tmp_path / "cam.dav"
    _gen(src, "-c:v", "libx264", "-c:a", "aac", "-f", "matroska")
    out = tmp_path / "out.mp4"

    ok, msg = service.convert(str(src), str(out), codec_video="h264", resolution="320x180")

    assert ok, msg
    assert not _is_copy(service.commands[0])


def test_bad_remux_falls_back_to_reencode(tmp_path, service, monkeypatch):
    src = tmp_path / "cam.dav"
    _gen(src, "-c:v", "libx264", "-c:a", "aac", "-f", "matroska")
    out = tmp_path / "out.mp4"
    monkeypatch.setattr(service, "_copy_output_is_valid", lambda *a, **k: False)

    ok, msg = service.convert(str(src), str(out), codec_video="h264", codec_audio="aac")

    assert ok, msg
    assert len(service.commands) == 2
    assert _is_copy(service.commands[0]) and not _is_copy(service.commands[1])
    assert _codecs(out)["video"] == "h264"


def test_non_dav_keeps_previous_rule(tmp_path, service):
    """For other containers, copy only when source and target codec are the same."""
    src = tmp_path / "movie.mkv"
    _gen(src, "-c:v", "libx265", "-x265-params", "log-level=none", "-c:a", "aac")
    out = tmp_path / "out.mp4"

    ok, msg = service.convert(str(src), str(out), codec_video="h264", codec_audio="aac")

    assert ok, msg
    assert not _is_copy(service.commands[0])
