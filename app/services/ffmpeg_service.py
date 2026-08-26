"""FFmpeg wrapper service for media conversion"""

import subprocess
import sys
import json
import threading
import time
from pathlib import Path
from typing import Optional, Callable, Dict, Tuple
import re

from app.utils.exceptions import (
    FFmpegException,
    FileValidationException,
    TimeoutException,
)
from app.utils.constants import (
    FFMPEG_EXECUTABLE,
    FFMPEG_PROBE_EXECUTABLE,
    FFMPEG_LOG_LEVEL,
    FFMPEG_TIMEOUT,
    FFMPEG_BUFFER_SIZE,
)
from .logging_service import LoggingService


# Suppress console window on Windows for every subprocess call
_NO_WINDOW = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0


class FFmpegService:
    """Service for FFmpeg operations"""

    _instance: Optional["FFmpegService"] = None
    _logger = LoggingService.get_logger()

    def __new__(cls) -> "FFmpegService":
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        """Initialize FFmpeg service"""
        self._verify_ffmpeg()
        self._verify_ffprobe()

    def _verify_ffmpeg(self) -> None:
        """Verify FFmpeg is available"""
        try:
            result = subprocess.run(
                [FFMPEG_EXECUTABLE, "-version"],
                capture_output=True,
                timeout=5,
                creationflags=_NO_WINDOW,
            )

            if result.returncode != 0:
                raise FFmpegException("FFmpeg não respondeu corretamente")

            self._logger.info("FFmpeg verificado com sucesso")

        except FileNotFoundError:
            raise FFmpegException(
                "FFmpeg não encontrado. O binário embarcado "
                "(pasta 'ffmpeg' ao lado do executável) está ausente "
                "ou a instalação está corrompida. "
                "Reinstale o PHOENIX Converter usando o instalador oficial."
            )

        except subprocess.TimeoutExpired:
            raise TimeoutException("FFmpeg não respondeu a tempo", 5.0)

    def _verify_ffprobe(self) -> None:
        """Verify FFprobe is available"""
        try:
            result = subprocess.run(
                [FFMPEG_PROBE_EXECUTABLE, "-version"],
                capture_output=True,
                timeout=5,
                creationflags=_NO_WINDOW,
            )

            if result.returncode != 0:
                self._logger.warning("FFprobe não está disponível")

        except FileNotFoundError:
            self._logger.warning("FFprobe não encontrado no PATH")

    def get_media_info(self, filepath: str) -> Dict:
        """Get media file information"""
        if not Path(filepath).exists():
            raise FileValidationException(
                f"Arquivo não encontrado: {filepath}"
            )

        try:
            result = subprocess.run(
                [
                    FFMPEG_PROBE_EXECUTABLE,
                    "-v",
                    "error",
                    "-show_format",
                    "-show_streams",
                    "-of",
                    "json",
                    filepath,
                ],
                capture_output=True,
                text=True,
                timeout=10,
                creationflags=_NO_WINDOW,
            )

            if result.returncode != 0:
                raise FFmpegException(
                    f"Erro ao obter informações: {result.stderr}",
                    result.returncode,
                )

            return json.loads(result.stdout)

        except json.JSONDecodeError:
            raise FFmpegException(
                "Erro ao decodificar saída do FFprobe"
            )

        except subprocess.TimeoutExpired:
            raise TimeoutException("FFprobe demorou demais", 10.0)

    def get_video_stream_info(self, filepath: str) -> Optional[Dict]:
        """Get the main video stream info"""
        try:
            info = self.get_media_info(filepath)
            streams = info.get("streams", [])

            for stream in streams:
                if stream.get("codec_type") == "video":
                    return stream

            return None

        except Exception as e:
            self._logger.error(
                f"Erro ao ler video stream info: {e}"
            )
            return None

    def get_duration(self, filepath: str) -> Optional[float]:
        """Get media duration in seconds"""
        try:
            info = self.get_media_info(filepath)

            if "format" in info and "duration" in info["format"]:
                return float(info["format"]["duration"])

            return None

        except Exception as e:
            self._logger.error(
                f"Erro ao obter duração: {e}"
            )
            return None

    def _create_watchdog(
        self,
        process: subprocess.Popen,
        cancel_event: threading.Event,
        output_path: str,
    ) -> threading.Thread:
        """Creates a watchdog thread to kill the process safely if cancelled"""

        def watchdog_loop():
            while process.poll() is None:
                if cancel_event.is_set():
                    self._logger.info(
                        f"Cancel event detected. "
                        f"Terminating process {process.pid}"
                    )

                    try:
                        process.terminate()

                        try:
                            process.wait(timeout=3.0)

                        except subprocess.TimeoutExpired:
                            self._logger.warning(
                                "Process refused to terminate, "
                                "forcing kill..."
                            )
                            process.kill()

                        # Cleanup temp output file
                        time.sleep(0.5)

                        if Path(output_path).exists():
                            Path(output_path).unlink()
                            self._logger.info(
                                f"Cleaned up partial file: {output_path}"
                            )

                    except Exception as e:
                        self._logger.error(
                            f"Error during process cancellation: {e}"
                        )

                    break

                time.sleep(0.5)

        thread = threading.Thread(
            target=watchdog_loop,
            daemon=True,
        )
        thread.start()

        return thread

    def _run_ffmpeg_with_progress(
        self,
        cmd: list,
        duration: Optional[float],
        output_path: str,
        progress_callback: Optional[Callable[[float], None]] = None,
        cancel_event: Optional[threading.Event] = None,
        pause_event: Optional[threading.Event] = None,
    ) -> Tuple[bool, str]:
        """Run FFmpeg command and capture progress"""

        self._logger.info(
            f"Running command: {' '.join(cmd)}"
        )

        process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            universal_newlines=True,
            bufsize=FFMPEG_BUFFER_SIZE,
            creationflags=_NO_WINDOW,
        )

        # Start watchdog to handle cancellation
        if cancel_event:
            self._create_watchdog(
                process,
                cancel_event,
                output_path,
            )

        time_pattern = re.compile(
            r"time=(\d+):(\d+):(\d+\.\d+)"
        )

        stderr_lines = []
        last_progress = 0.0
        last_update_time = time.time()

        try:
            while True:
                # Check cancellation at every iteration
                if cancel_event and cancel_event.is_set():
                    process.terminate()

                    try:
                        process.wait(timeout=2.0)

                    except subprocess.TimeoutExpired:
                        process.kill()

                    return False, "Conversão cancelada pelo usuário"

                # Pause handling with reduced busy wait
                if pause_event and pause_event.is_set():
                    time.sleep(0.2)
                    continue

                line = process.stderr.readline()

                if line == "" and process.poll() is not None:
                    break

                if line:
                    stderr_lines.append(line)

                    if len(stderr_lines) > 50:
                        stderr_lines.pop(0)

                    match = time_pattern.search(line)

                    if match and duration and progress_callback:
                        # Throttle updates to avoid UI redraw lag
                        current_time = time.time()

                        if current_time - last_update_time > 0.1:
                            hours, minutes, seconds = match.groups()

                            elapsed = (
                                int(hours) * 3600
                                + int(minutes) * 60
                                + float(seconds)
                            )

                            progress = min(
                                100.0,
                                (elapsed / duration) * 100.0,
                            )

                            # Only emit if progress moved noticeably
                            if progress >= last_progress + 0.5:
                                progress_callback(progress)
                                last_progress = progress
                                last_update_time = current_time

            returncode = process.wait(
                timeout=FFMPEG_TIMEOUT
            )

            if cancel_event and cancel_event.is_set():
                return False, "Conversão cancelada pelo usuário"

            if returncode != 0:
                error_msg = "".join(
                    stderr_lines[-20:]
                ).strip()

                # Classify error for retry engine
                if (
                    "Error while decoding" in error_msg
                    or "Invalid data found" in error_msg
                ):
                    error_msg = (
                        "CORRUPTION_DETECTED|" + error_msg
                    )

                return False, f"Erro no FFmpeg: {error_msg}"

            if progress_callback:
                progress_callback(100.0)

            return True, "Conversão concluída com sucesso"

        except subprocess.TimeoutExpired:
            process.kill()
            return False, "Conversão expirou por timeout"

        finally:
            # Ensure file descriptors are closed to prevent leaks
            if process.stdout:
                process.stdout.close()

            if process.stderr:
                process.stderr.close()

    def convert(
        self,
        input_path: str,
        output_path: str,
        codec_video: str = "h264",
        codec_audio: str = "aac",
        bitrate_video: str = "5000k",
        bitrate_audio: str = "192k",
        fps: int = 30,
        resolution: Optional[str] = None,
        progress_callback: Optional[Callable[[float], None]] = None,
        gpu_acceleration: Optional[Dict] = None,
        cancel_event: Optional[threading.Event] = None,
        pause_event: Optional[threading.Event] = None,
        **kwargs,
    ) -> Tuple[bool, str]:
        """Convert media file"""

        if not Path(input_path).exists():
            raise FileValidationException(
                f"Arquivo de entrada não encontrado: {input_path}"
            )

        output_path_obj = Path(output_path)
        output_path_obj.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        try:
            # PERFORMANCE: probe the input file once and reuse the result.
            try:
                media_info = self.get_media_info(input_path)

            except Exception as e:
                self._logger.error(
                    f"Erro ao obter informações de mídia: {e}"
                )
                media_info = {}

            duration: Optional[float] = None

            fmt_info = media_info.get("format", {})

            if "duration" in fmt_info:
                try:
                    duration = float(
                        fmt_info["duration"]
                    )

                except (TypeError, ValueError):
                    duration = None

            # SMART STREAM COPY
            is_stream_copy = False

            video_stream = next(
                (
                    s
                    for s in media_info.get("streams", [])
                    if s.get("codec_type") == "video"
                ),
                None,
            )

            vcodec_param = codec_video

            if gpu_acceleration:
                vcodec_param = gpu_acceleration.get(
                    "vcodec",
                    codec_video,
                )

            orig_bitrate_bps: Optional[int] = None

            if video_stream:
                orig_codec = video_stream.get(
                    "codec_name",
                    "",
                )

                # Determine original bitrate
                try:
                    raw_bitrate = video_stream.get(
                        "bit_rate"
                    )

                    if raw_bitrate:
                        orig_bitrate_bps = int(
                            raw_bitrate
                        )

                except (TypeError, ValueError):
                    orig_bitrate_bps = None

                if orig_bitrate_bps is None:
                    try:
                        fmt_bitrate = fmt_info.get(
                            "bit_rate"
                        )

                        if fmt_bitrate:
                            orig_bitrate_bps = int(
                                fmt_bitrate
                            )

                    except (TypeError, ValueError):
                        orig_bitrate_bps = None

                # Smart stream copy
                if (
                    output_path.lower().endswith(".mp4")
                    and not resolution
                ):
                    if (
                        codec_video == "h264"
                        and orig_codec == "h264"
                    ) or (
                        codec_video == "hevc"
                        and orig_codec == "hevc"
                    ):
                        self._logger.info(
                            "Smart Stream Copy habilitado. "
                            "Ignorando reencode."
                        )
                        is_stream_copy = True

            # Build FFmpeg command
            cmd = [
                FFMPEG_EXECUTABLE,
                "-loglevel",
                FFMPEG_LOG_LEVEL,
                "-y",
            ]

            # Add tolerance for bad timestamps
            cmd.extend(
                [
                    "-fflags",
                    "+igndts+genpts",
                    "-async",
                    "1",
                    "-vsync",
                    "1",
                ]
            )

            cmd.extend(
                [
                    "-i",
                    input_path,
                ]
            )

            if is_stream_copy:
                cmd.extend(
                    [
                        "-c:v",
                        "copy",
                        "-c:a",
                        "copy",
                    ]
                )

            else:
                # Use specified codecs
                target_bitrate = bitrate_video

                try:
                    requested_bps = (
                        int(
                            str(bitrate_video)
                            .lower()
                            .rstrip("k")
                        )
                        * 1000
                    )

                    if (
                        orig_bitrate_bps
                        and requested_bps > orig_bitrate_bps
                    ):
                        target_bitrate = (
                            f"{max(orig_bitrate_bps // 1000, 1)}k"
                        )

                        self._logger.info(
                            f"Bitrate solicitado ({bitrate_video}) "
                            f"excede o original "
                            f"({orig_bitrate_bps // 1000}k). "
                            f"Ajustando para {target_bitrate}."
                        )

                except (ValueError, TypeError):
                    pass

                cmd.extend(
                    [
                        "-c:v",
                        vcodec_param,
                    ]
                )

                cmd.extend(
                    [
                        "-b:v",
                        target_bitrate,
                    ]
                )

                # Constrain peak rate
                if not gpu_acceleration:
                    cmd.extend(
                        [
                            "-maxrate",
                            target_bitrate,
                            "-bufsize",
                            target_bitrate,
                        ]
                    )

                cmd.extend(
                    [
                        "-r",
                        str(fps),
                    ]
                )

                # Add resolution if specified
                if resolution and resolution != "original":
                    cmd.extend(
                        [
                            "-s",
                            resolution,
                        ]
                    )

                # Add audio codec
                cmd.extend(
                    [
                        "-acodec",
                        (
                            gpu_acceleration.get(
                                "acodec",
                                codec_audio,
                            )
                            if gpu_acceleration
                            else codec_audio
                        ),
                    ]
                )

                cmd.extend(
                    [
                        "-b:a",
                        bitrate_audio,
                    ]
                )

                # Fast preset for GPU if available
                if (
                    gpu_acceleration
                    and "nvenc" in vcodec_param
                ):
                    cmd.extend(
                        [
                            "-preset",
                            "p2",
                            "-spatial-aq",
                            "1",
                        ]
                    )

                elif not gpu_acceleration:
                    cmd.extend(
                        [
                            "-preset",
                            "veryfast",
                        ]
                    )

            cmd.append(str(output_path_obj))

            success, message = self._run_ffmpeg_with_progress(
                cmd,
                duration,
                str(output_path_obj),
                progress_callback,
                cancel_event,
                pause_event,
            )

            # Fallback for .dav if needed and not cancelled
            if (
                not success
                and input_path.lower().endswith(".dav")
                and not (
                    cancel_event
                    and cancel_event.is_set()
                )
            ):
                self._logger.warning(
                    "Falha na conversão DAV, "
                    "tentando fallback re-encode seguro"
                )

                fallback_cmd = [
                    FFMPEG_EXECUTABLE,
                    "-loglevel",
                    FFMPEG_LOG_LEVEL,
                    "-y",
                    "-fflags",
                    "+igndts+genpts",
                    "-err_detect",
                    "ignore_err",
                    "-i",
                    input_path,
                    "-map",
                    "0:v:0",
                    "-map",
                    "0:a?",
                    "-c:v",
                    "libx264",
                    "-preset",
                    "ultrafast",
                    "-crf",
                    "28",
                    "-c:a",
                    "aac",
                    "-b:a",
                    "128k",
                    "-r",
                    str(fps),
                    "-max_muxing_queue_size",
                    "1024",
                    str(output_path_obj),
                ]

                success, message = (
                    self._run_ffmpeg_with_progress(
                        fallback_cmd,
                        duration,
                        str(output_path_obj),
                        progress_callback,
                        cancel_event,
                        pause_event,
                    )
                )

            if success:
                if (
                    not output_path_obj.exists()
                    or output_path_obj.stat().st_size == 0
                ):
                    return (
                        False,
                        "Arquivo de saída não foi criado",
                    )

            return success, message

        except Exception as e:
            self._logger.error(
                f"Erro na conversão: {e}"
            )
            return False, f"Erro: {str(e)}"