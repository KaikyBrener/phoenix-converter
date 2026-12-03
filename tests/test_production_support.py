"""Packaging/production support: data folders, bundled FFmpeg, no console flash, GPU, selftest."""

import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from app.services.ffmpeg_service import FFmpegService
from app.services.gpu_service import GPUService
from app.utils import paths, process_utils, system_utils

needs_ffmpeg = pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="ffmpeg not installed")


# ---- where data lives --------------------------------------------------------------

def test_windows_user_data_dir_uses_localappdata():
    result = paths.user_data_dir(system="Windows", env={"LOCALAPPDATA": r"C:\Users\ana\AppData\Local"},
                                 home=Path("/home/ana"))
    assert result == Path(r"C:\Users\ana\AppData\Local") / "PHOENIX Converter"


def test_windows_user_data_dir_without_env_falls_back_to_home():
    assert paths.user_data_dir(system="Windows", env={}, home=Path("/h")) == \
        Path("/h") / "AppData" / "Local" / "PHOENIX Converter"


def test_other_platform_data_dirs():
    assert paths.user_data_dir(system="Darwin", env={}, home=Path("/h")) == \
        Path("/h/Library/Application Support/PHOENIX Converter")
    assert paths.user_data_dir(system="Linux", env={"XDG_DATA_HOME": "/x"}, home=Path("/h")) == \
        Path("/x/phoenix-converter")
    assert paths.user_data_dir(system="Linux", env={}, home=Path("/h")) == \
        Path("/h/.local/share/phoenix-converter")


def test_data_dir_is_project_when_running_from_source_and_user_dir_when_packaged(monkeypatch):
    assert paths.data_dir() == paths.project_dir()
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    assert paths.data_dir() == paths.user_data_dir()
    assert paths.data_dir() != paths.project_dir()


# ---- bundled FFmpeg ----------------------------------------------------------------

def test_bundled_ffmpeg_wins_over_path(tmp_path, monkeypatch):
    import platform
    (tmp_path / "ffmpeg").mkdir()
    filename = "ffmpeg.exe" if platform.system() == "Windows" else "ffmpeg"
    bundled = tmp_path / "ffmpeg" / filename
    bundled.write_text("x")
    monkeypatch.setattr(paths, "bundle_dir", lambda: tmp_path)
    monkeypatch.setattr(paths, "project_dir", lambda: tmp_path / "nowhere")

    assert paths.find_binary("ffmpeg") == str(bundled)


def test_falls_back_to_path_then_to_bare_name(tmp_path, monkeypatch):
    monkeypatch.setattr(paths, "bundle_dir", lambda: tmp_path)
    monkeypatch.setattr(paths, "project_dir", lambda: tmp_path)
    monkeypatch.setattr(sys, "executable", str(tmp_path / "python"))

    monkeypatch.setattr(shutil, "which", lambda name: f"/usr/bin/{name}")
    assert paths.find_binary("ffmpeg") == "/usr/bin/ffmpeg"
    monkeypatch.setattr(shutil, "which", lambda name: None)
    assert paths.find_binary("ffmpeg") == "ffmpeg"


def test_windows_looks_for_exe_files():
    assert all(str(c).endswith("ffmpeg.exe") for c in paths.binary_candidates("ffmpeg", system="Windows"))


# ---- no console window / UTF-8 -----------------------------------------------------

def test_windows_subprocesses_hide_the_console_window(monkeypatch):
    monkeypatch.setattr(sys, "platform", "win32")
    monkeypatch.setattr(subprocess, "CREATE_NO_WINDOW", 0x08000000, raising=False)

    assert process_utils.subprocess_kwargs()["creationflags"] == 0x08000000
    text = process_utils.subprocess_kwargs(text=True)
    assert text["encoding"] == "utf-8" and text["errors"] == "replace"


def test_other_platforms_add_no_creationflags(monkeypatch):
    monkeypatch.setattr(sys, "platform", "linux")
    assert "creationflags" not in process_utils.subprocess_kwargs()


def test_every_subprocess_call_in_the_app_hides_the_console():
    """Guard: a call without subprocess_kwargs would flash a console window on Windows."""
    root = Path(__file__).parent.parent / "app"
    offenders = []
    for path in root.rglob("*.py"):
        text = path.read_text(encoding="utf-8")
        for match in __import__("re").finditer(r"subprocess\.(run|Popen)\(", text):
            call = text[match.start(): match.start() + 600]
            if "subprocess_kwargs" not in call.split("\n\n")[0]:
                offenders.append(f"{path.name}:{text[:match.start()].count(chr(10)) + 1}")
    assert not offenders, offenders


# ---- GPU ---------------------------------------------------------------------------

def test_amd_graphics_are_not_mistaken_for_intel():
    vendors = system_utils.classify_gpu_names(
        ["Intel(R) UHD Graphics 630", "AMD Radeon RX 6600", "NVIDIA GeForce RTX 3060"])
    assert vendors == {"nvidia": ["NVIDIA GeForce RTX 3060"],
                       "intel": ["Intel(R) UHD Graphics 630"],
                       "amd": ["AMD Radeon RX 6600"]}


def test_controller_list_parsing_handles_wmic_header_and_blanks():
    assert system_utils.parse_video_controller_names("Name  \r\nAMD Radeon RX 6600\r\n\r\n") == \
        ["AMD Radeon RX 6600"]


def test_windows_amd_only_machine_selects_amd(monkeypatch):
    monkeypatch.setattr(system_utils.platform, "system", lambda: "Windows")

    def fake_run(command, timeout=10):
        if command[0] == "powershell":
            return "AMD Radeon(TM) Graphics\r\n"
        return None  # nvidia-smi absent

    monkeypatch.setattr(system_utils, "_run_text", fake_run)
    info = system_utils.get_gpu_info()

    assert info["primary_gpu"] == "amd"
    assert info["amd"]["available"] and not info["intel"]["available"]


def _gpu_service(monkeypatch, info, working):
    service = object.__new__(GPUService)
    service._gpu_info = info
    monkeypatch.setattr(GPUService, "encoder_works", classmethod(lambda cls, encoder: encoder in working))
    return service


def test_picks_the_first_encoder_that_really_works(monkeypatch):
    info = {"nvidia": {"available": True}, "primary_gpu": "nvidia"}
    # NVENC is detected but does not work (old driver): falls through to AMF
    service = _gpu_service(monkeypatch, info, working={"h264_amf"})

    assert service.get_gpu_acceleration_params("h264")["vcodec"] == "h264_amf"


def test_uses_the_codec_of_the_task_not_always_hevc(monkeypatch):
    info = {"nvidia": {"available": True}, "primary_gpu": "nvidia"}
    service = _gpu_service(monkeypatch, info, working={"h264_nvenc", "hevc_nvenc"})

    assert service.get_gpu_acceleration_params("h264")["vcodec"] == "h264_nvenc"
    assert service.get_gpu_acceleration_params("hevc")["vcodec"] == "hevc_nvenc"
    assert service.get_gpu_acceleration_params("h265")["vcodec"] == "hevc_nvenc"


def test_no_working_encoder_means_cpu(monkeypatch):
    service = _gpu_service(monkeypatch, {"primary_gpu": None}, working=set())
    assert service.get_gpu_acceleration_params("h264") == {}


@needs_ffmpeg
def test_encoder_probe_really_runs_ffmpeg():
    assert GPUService.encoder_works("libx264") is True
    assert GPUService.encoder_works("h264_does_not_exist") is False


@needs_ffmpeg
def test_gpu_encoder_failure_falls_back_to_cpu(tmp_path):
    src = tmp_path / "in.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=size=320x180:rate=25",
                    "-t", "2", "-c:v", "mpeg4", str(src)], check=True)
    service = FFmpegService()
    commands = []
    original = service._run_ffmpeg_with_progress
    service._run_ffmpeg_with_progress = lambda cmd, *a, **k: (commands.append(cmd), original(cmd, *a, **k))[1]

    ok, message = service.convert(str(src), str(tmp_path / "out.mp4"), codec_video="h264",
                                  gpu_acceleration={"vcodec": "h264_does_not_exist", "acodec": "aac"})

    assert ok, message
    assert len(commands) == 2
    assert "h264_does_not_exist" in commands[0] and "h264_does_not_exist" not in commands[1]


def test_reencode_command_has_no_deprecated_options():
    cmd = FFmpegService.__new__(FFmpegService)._build_encode_command(
        "in.dav", "out.mp4", "h264", "aac", "5000k", "192k", 30, None, None)
    assert "-async" not in cmd and "-vsync" not in cmd


# ---- selftest ----------------------------------------------------------------------

@needs_ffmpeg
def test_selftest_passes_and_saves_report(tmp_path, monkeypatch):
    from app import selftest
    monkeypatch.setattr(selftest, "DATA_DIR", tmp_path)

    output = []
    code = selftest.main(["--selftest"], write=output.append)

    report = (tmp_path / "selftest.txt").read_text(encoding="utf-8")
    assert code == 0, report
    assert "RESULTADO: TUDO OK" in report and report == output[0]
    assert "remux" in report


def test_selftest_reports_failure_when_ffmpeg_is_missing(monkeypatch):
    from app import selftest
    monkeypatch.setattr(selftest, "FFMPEG_EXECUTABLE", "/no/such/ffmpeg")
    monkeypatch.setattr(selftest, "FFMPEG_PROBE_EXECUTABLE", "/no/such/ffprobe")

    ok, text = selftest.run_selftest()

    assert ok is False and "[FALHA] ffmpeg" in text
