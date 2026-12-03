"""Self-test of an installation: ``PHOENIX_Converter.exe --selftest [arquivo.dav]``.

Checks, on the real machine, everything a conversion depends on (FFmpeg, writable data
folders, database, GPU encoders) and runs real conversions of generated clips. Optionally
converts a file you provide and reports how it was converted and how long it took.

The packaged app has no console, so the report is also written to ``selftest.txt`` in the
data folder.
"""

import json
import platform
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Callable, List, Optional, Tuple

from app import __version__
from app.utils.constants import (
    DATA_DIR, DATABASE_DIR, FFMPEG_EXECUTABLE, FFMPEG_PROBE_EXECUTABLE, LOGS_DIR, TEMP_DIR,
)
from app.utils.paths import is_frozen
from app.utils.process_utils import subprocess_kwargs

REPORT_NAME = "selftest.txt"


class Report:
    def __init__(self) -> None:
        self.lines: List[str] = []
        self.failures = 0

    def info(self, text: str) -> None:
        self.lines.append(f"      {text}")

    def check(self, name: str, ok: bool, detail: str = "") -> bool:
        if not ok:
            self.failures += 1
        self.lines.append(f"[{'OK' if ok else 'FALHA'}] {name}" + (f" - {detail}" if detail else ""))
        return ok

    def section(self, title: str) -> None:
        self.lines.append("")
        self.lines.append(f"== {title}")

    def text(self) -> str:
        verdict = "TUDO OK" if self.failures == 0 else f"{self.failures} FALHA(S)"
        return "\n".join(self.lines + ["", f"RESULTADO: {verdict}"]) + "\n"


def _run(cmd: List[str], timeout: int = 120) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, capture_output=True, timeout=timeout, **subprocess_kwargs(text=True))


def _probe(path: Path) -> dict:
    out = _run([FFMPEG_PROBE_EXECUTABLE, "-v", "error", "-show_streams", "-show_format",
                "-of", "json", str(path)], timeout=30)
    return json.loads(out.stdout) if out.returncode == 0 else {}


def _generate(path: Path, *codec_args: str, seconds: int = 3) -> bool:
    result = _run([FFMPEG_EXECUTABLE, "-v", "error", "-y",
                   "-f", "lavfi", "-i", "testsrc2=size=640x360:rate=25",
                   "-f", "lavfi", "-i", "sine=frequency=440",
                   "-t", str(seconds), *codec_args, str(path)])
    return result.returncode == 0 and path.exists()


def _check_environment(report: Report) -> None:
    report.section("Ambiente")
    report.check("Versão", True, f"PHOENIX Converter {__version__} ({'empacotado' if is_frozen() else 'código-fonte'})")
    report.info(f"Sistema: {platform.platform()} {platform.machine()} | Python {platform.python_version()}")
    report.info(f"Pasta de dados: {DATA_DIR}")
    for label, folder in (("Dados", DATABASE_DIR), ("Logs", LOGS_DIR), ("Temporários", TEMP_DIR)):
        try:
            folder.mkdir(parents=True, exist_ok=True)
            probe = folder / ".selftest_write"
            probe.write_text("ok", encoding="utf-8")
            probe.unlink()
            report.check(f"Pasta gravável: {label}", True, str(folder))
        except OSError as e:
            report.check(f"Pasta gravável: {label}", False, f"{folder}: {e}")


def _check_ffmpeg(report: Report) -> bool:
    report.section("FFmpeg")
    ok = True
    for label, exe in (("ffmpeg", FFMPEG_EXECUTABLE), ("ffprobe", FFMPEG_PROBE_EXECUTABLE)):
        try:
            result = _run([exe, "-version"], timeout=15)
            version = result.stdout.splitlines()[0] if result.returncode == 0 and result.stdout else "?"
            ok &= report.check(label, result.returncode == 0, f"{exe} | {version}")
        except Exception as e:
            ok &= report.check(label, False, f"{exe}: {e}")
    return ok


def _check_gpu(report: Report) -> None:
    report.section("GPU")
    from app.services.gpu_service import GPUService
    gpu = GPUService()
    info = gpu.get_full_gpu_info()
    report.info(f"Detectado: {info.get('devices') or 'nenhuma GPU'} (principal: {info.get('primary_gpu')})")
    working = []
    for codec in ("h264", "hevc"):
        for vendor, suffix in GPUService.ENCODER_SUFFIX.items():
            encoder = f"{codec}_{suffix}"
            if GPUService.encoder_works(encoder):
                working.append(encoder)
    # Not a failure when absent: the app encodes on the CPU
    report.check("Encoders de GPU funcionais", True, ", ".join(working) if working else "nenhum (usará CPU)")


def _check_database(report: Report) -> None:
    report.section("Banco de dados")
    try:
        from app.database.database_manager import DatabaseManager
        connection = DatabaseManager().get_connection()
        tables = {row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        report.check("SQLite e migrations", "conversions" in tables, f"{DATABASE_DIR / 'phoenix.db'}")
    except Exception as e:
        report.check("SQLite e migrations", False, str(e))


def _convert(report: Report, name: str, source: Path, out: Path, expect_copy: Optional[bool], **kwargs) -> None:
    from app.services.ffmpeg_service import FFmpegService
    service = FFmpegService()
    commands: List[list] = []
    original = service._run_ffmpeg_with_progress

    def spy(cmd, *args, **kw):
        commands.append(cmd)
        return original(cmd, *args, **kw)

    service._run_ffmpeg_with_progress = spy
    started = time.time()
    ok, message = service.convert(str(source), str(out), codec_video="h264", codec_audio="aac", **kwargs)
    elapsed = time.time() - started
    first = commands[0] if commands else []
    copied = "-c:v" in first and first[first.index("-c:v") + 1] == "copy"
    mode = "remux (sem recodificar)" if copied else "re-encode"
    size = f"{out.stat().st_size / 1024:.0f} KB" if out.exists() else "sem arquivo"
    good = ok and out.exists() and bool(_probe(out).get("streams"))
    if expect_copy is not None:
        good = good and copied == expect_copy
    report.check(name, good, f"{mode} em {elapsed:.1f}s, {size}" + ("" if ok else f" | {message}"))


def _check_conversions(report: Report, user_file: Optional[Path]) -> None:
    report.section("Conversões reais")
    with tempfile.TemporaryDirectory(prefix="phoenix_selftest_") as tmp:
        tmp_dir = Path(tmp)
        dav = tmp_dir / "teste_ação.dav"  # accented name on purpose
        if _generate(dav, "-c:v", "libx264", "-c:a", "pcm_alaw", "-f", "matroska"):
            _convert(report, "DAV -> MP4 (remux, áudio G.711, nome com acento)", dav, tmp_dir / "remux_ação.mp4", True)
            _convert(report, "DAV -> MP4 recodificando (320x180, CPU)", dav, tmp_dir / "encode.mp4", False,
                     resolution="320x180")
        else:
            report.check("Gerar vídeo de teste", False, "FFmpeg não conseguiu criar o clipe")

        from app.services.gpu_service import GPUService
        gpu_params = GPUService().get_gpu_acceleration_params("h264")
        if gpu_params and dav.exists():
            _convert(report, f"Recodificar na GPU ({gpu_params['vcodec']})", dav, tmp_dir / "gpu.mp4", False,
                     resolution="320x180", gpu_acceleration=gpu_params)

    if user_file is not None:
        report.section(f"Seu arquivo: {user_file.name}")
        if not user_file.exists():
            report.check("Arquivo encontrado", False, str(user_file))
            return
        info = _probe(user_file)
        for stream in info.get("streams", []):
            report.info(f"stream {stream.get('index')}: {stream.get('codec_type')} {stream.get('codec_name')}"
                        f" {stream.get('width', '')}x{stream.get('height', '')}".rstrip("x"))
        with tempfile.TemporaryDirectory(prefix="phoenix_selftest_") as tmp:
            _convert(report, "Conversão do seu arquivo para MP4", user_file, Path(tmp) / "saida.mp4", None)


def run_selftest(user_file: Optional[str] = None) -> Tuple[bool, str]:
    """Run every check and return (all_ok, report text)"""
    report = Report()
    _check_environment(report)
    if _check_ffmpeg(report):
        _check_gpu(report)
        _check_conversions(report, Path(user_file) if user_file else None)
    _check_database(report)
    return report.failures == 0, report.text()


def main(argv: List[str], write: Callable[[str], None] = print) -> int:
    """Entry point for ``--selftest [file]``: print, save ``selftest.txt`` and return an exit code"""
    user_file = next((a for a in argv if a != "--selftest" and not a.startswith("-")), None)
    ok, text = run_selftest(user_file)
    try:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        (DATA_DIR / REPORT_NAME).write_text(text, encoding="utf-8")
    except OSError:
        pass
    write(text)
    return 0 if ok else 1
