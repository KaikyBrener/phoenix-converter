"""Conversão de um .dav REAL de DVR (Dahua, contêiner `dhav`).

O arquivo não é versionado (filmagem real). Coloque-o em `tests/data/camera_real.dav`
ou aponte a variável de ambiente PHOENIX_TEST_DAV; sem ele, estes testes são pulados.
"""

import os
import shutil
import subprocess
import time
from pathlib import Path

import pytest

from app.services.ffmpeg_service import FFmpegService

DAV = Path(os.environ.get("PHOENIX_TEST_DAV", Path(__file__).parent / "data" / "camera_real.dav"))

pytestmark = [
    pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="ffmpeg not installed"),
    pytest.mark.skipif(not DAV.exists(), reason="DAV real não encontrado (tests/data/camera_real.dav)"),
]


def _ffprobe(path, entries, *extra):
    return subprocess.run(
        ["ffprobe", "-v", "error", *extra, "-show_entries", entries, "-of", "default=nw=1", str(path)],
        capture_output=True, text=True, check=True,
    ).stdout


def _field(text, name):
    return next(line.split("=", 1)[1] for line in text.splitlines() if line.startswith(f"{name}="))


def _decoded_md5(path):
    return subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(path), "-map", "0:v:0", "-an",
         "-vsync", "passthrough", "-f", "md5", "-"],
        capture_output=True, text=True, check=True,
    ).stdout.strip()


@pytest.fixture(scope="module")
def converted(tmp_path_factory):
    service = FFmpegService()
    commands = []
    original = service._run_ffmpeg_with_progress

    def spy(cmd, *args, **kwargs):
        commands.append(cmd)
        return original(cmd, *args, **kwargs)

    service._run_ffmpeg_with_progress = spy
    out = tmp_path_factory.mktemp("real_dav") / "out.mp4"

    started = time.time()
    ok, message = service.convert(str(DAV), str(out), codec_video="h264", codec_audio="aac")
    elapsed = time.time() - started
    return {"ok": ok, "message": message, "out": out, "commands": commands, "elapsed": elapsed}


def test_real_dav_converts_by_remux_not_reencode(converted):
    assert converted["ok"], converted["message"]
    assert len(converted["commands"]) == 1
    cmd = converted["commands"][0]
    assert cmd[cmd.index("-c:v") + 1] == "copy"


def test_real_dav_conversion_is_fast(converted):
    # Re-encode of this 9 min clip takes ~100 s on 4 cores; remux takes well under a second.
    assert converted["elapsed"] < 20


def test_real_dav_output_is_a_playable_mp4_starting_at_zero(converted):
    out = converted["out"]
    info = _ffprobe(out, "stream=codec_name,start_time:format=format_name,duration", "-select_streams", "v:0")

    assert _field(info, "codec_name") == "h264"
    assert "mp4" in _field(info, "format_name")
    assert float(_field(info, "start_time")) == pytest.approx(0, abs=0.1)  # DAV starts at a Unix timestamp
    source_duration = float(_field(_ffprobe(DAV, "format=duration"), "duration"))
    assert float(_field(info, "duration")) == pytest.approx(source_duration, abs=1.0)


def test_real_dav_video_is_bit_identical_after_remux(converted):
    """Remux must not touch the picture: every decoded frame matches the original."""
    assert _decoded_md5(converted["out"]) == _decoded_md5(DAV)
