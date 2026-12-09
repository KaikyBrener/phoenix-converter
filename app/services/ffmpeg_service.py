"""FFmpeg wrapper service for media conversion"""

import subprocess
import json
import threading
import time
from pathlib import Path
from typing import Optional, Callable, Dict, Tuple
import re

try:
    import psutil
except ImportError:  # pause/resume of the FFmpeg process is then unavailable
    psutil = None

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
    FFMPEG_STALL_TIMEOUT,
    FFMPEG_BUFFER_SIZE,
)
from app.utils.process_utils import subprocess_kwargs
from .logging_service import LoggingService


# Failure messages that another attempt cannot fix: neither the fallbacks of convert() nor the
# retries of the queue run for them (they only repeat the wait or the same error)
OUTPUT_EXISTS_MESSAGE = "Arquivo de saída já existe e não será sobrescrito"
STALL_TIMEOUT_MESSAGE = "Conversão expirou por timeout"
DISK_FULL_MESSAGE = "Espaço em disco insuficiente no destino"
INPUT_MISSING_MESSAGE = "Arquivo de entrada não encontrado"
PERMANENT_FAILURES = (
    OUTPUT_EXISTS_MESSAGE, STALL_TIMEOUT_MESSAGE, DISK_FULL_MESSAGE, INPUT_MISSING_MESSAGE,
)


def is_permanent_failure(message: str) -> bool:
    """True when retrying the conversion cannot succeed"""
    return any(marker in (message or "") for marker in PERMANENT_FAILURES)


class FFmpegService:
    """Service for FFmpeg operations"""
    
    _instance: Optional['FFmpegService'] = None
    _logger = LoggingService.get_logger()
    
    def __new__(cls) -> 'FFmpegService':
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
                [FFMPEG_EXECUTABLE, '-version'],
                capture_output=True,
                timeout=5,
                **subprocess_kwargs(),
            )
            if result.returncode != 0:
                raise FFmpegException("FFmpeg não respondeu corretamente")
            self._logger.info("FFmpeg verificado com sucesso")
        except FileNotFoundError:
            raise FFmpegException(
                "FFmpeg não encontrado. Instale FFmpeg e adicione ao PATH."
            )
        except subprocess.TimeoutExpired:
            raise TimeoutException("FFmpeg não respondeu a tempo", 5.0)
    
    def _verify_ffprobe(self) -> None:
        """Verify FFprobe is available"""
        try:
            result = subprocess.run(
                [FFMPEG_PROBE_EXECUTABLE, '-version'],
                capture_output=True,
                timeout=5,
                **subprocess_kwargs(),
            )
            if result.returncode != 0:
                self._logger.warning("FFprobe não está disponível")
        except FileNotFoundError:
            self._logger.warning("FFprobe não encontrado no PATH")
    
    def get_media_info(self, filepath: str) -> Dict:
        """Get media file information"""
        if not Path(filepath).exists():
            raise FileValidationException(f"Arquivo não encontrado: {filepath}")
        
        try:
            result = subprocess.run(
                [
                    FFMPEG_PROBE_EXECUTABLE,
                    '-v', 'error',
                    '-show_format',
                    '-show_streams',
                    '-of', 'json',
                    filepath,
                ],
                capture_output=True,
                timeout=10,
                **subprocess_kwargs(text=True),
            )
            
            if result.returncode != 0:
                raise FFmpegException(
                    f"Erro ao obter informações: {result.stderr}",
                    result.returncode
                )
            
            return json.loads(result.stdout)
        
        except json.JSONDecodeError:
            raise FFmpegException("Erro ao decodificar saída do FFprobe")
        except subprocess.TimeoutExpired:
            raise TimeoutException("FFprobe demorou demais", 10.0)
            
    def get_video_stream_info(self, filepath: str) -> Optional[Dict]:
        """Get the main video stream info"""
        try:
            info = self.get_media_info(filepath)
            streams = info.get('streams', [])
            for stream in streams:
                if stream.get('codec_type') == 'video':
                    return stream
            return None
        except Exception as e:
            self._logger.error(f"Erro ao ler video stream info: {e}")
            return None
    
    def get_duration(self, filepath: str) -> Optional[float]:
        """Get media duration in seconds"""
        try:
            info = self.get_media_info(filepath)
            if 'format' in info and 'duration' in info['format']:
                return float(info['format']['duration'])
            return None
        except Exception as e:
            self._logger.error(f"Erro ao obter duração: {e}")
            return None
            
    def _create_watchdog(
        self,
        process: subprocess.Popen,
        cancel_event: Optional[threading.Event],
        output_path: str,
        pause_event: Optional[threading.Event] = None,
        activity: Optional[Dict] = None,
    ) -> threading.Thread:
        """Watch the FFmpeg process: suspend/resume it on pause, kill it on cancel.

        Pausing really suspends the process (psutil: SIGSTOP/SIGCONT on POSIX,
        NtSuspendProcess on Windows), so FFmpeg stops using CPU/GPU instead of
        just having its output ignored.

        ``activity['last']`` is the monotonic time of FFmpeg's last output line (the reader
        updates it). With no output for FFMPEG_STALL_TIMEOUT seconds, outside a pause, the
        process is killed and ``activity['timed_out']`` is set.
        """
        def watchdog_loop():
            proc = None
            suspended = False
            if psutil is None:
                if pause_event is not None:
                    self._logger.warning("psutil indisponível: pausa não será aplicada ao FFmpeg")
            else:
                try:
                    proc = psutil.Process(process.pid)
                except psutil.Error as e:
                    self._logger.warning(f"Could not attach to FFmpeg process: {e}")

            def set_suspended(value: bool) -> None:
                nonlocal suspended
                if proc is None or value == suspended:
                    return
                try:
                    proc.suspend() if value else proc.resume()
                    suspended = value
                    self._logger.info(
                        f"FFmpeg process {process.pid} {'suspended' if value else 'resumed'}"
                    )
                except psutil.Error as e:
                    self._logger.warning(f"Could not change FFmpeg process state: {e}")

            while process.poll() is None:
                if cancel_event is not None and cancel_event.is_set():
                    self._logger.info(f"Cancel event detected. Terminating process {process.pid}")
                    try:
                        # A stopped process cannot handle termination: wake it first
                        set_suspended(False)
                        process.terminate()
                        try:
                            process.wait(timeout=3.0)
                        except subprocess.TimeoutExpired:
                            self._logger.warning("Process refused to terminate, forcing kill...")
                            process.kill()
                            
                        # Cleanup temp output file
                        time.sleep(0.5) # Wait for file lock release
                        if Path(output_path).exists():
                            Path(output_path).unlink()
                            self._logger.info(f"Cleaned up partial file: {output_path}")
                    except Exception as e:
                        self._logger.error(f"Error during process cancellation: {e}")
                    break

                if pause_event is not None:
                    set_suspended(pause_event.is_set())

                if activity is not None:
                    if pause_event is not None and pause_event.is_set():
                        activity['last'] = time.monotonic()  # a pause is not a hang
                    elif time.monotonic() - activity['last'] > FFMPEG_STALL_TIMEOUT:
                        self._logger.error(
                            f"FFmpeg {process.pid} sem progresso há {FFMPEG_STALL_TIMEOUT}s; encerrando"
                        )
                        activity['timed_out'] = True
                        process.kill()
                        break

                time.sleep(0.2)
                
        thread = threading.Thread(target=watchdog_loop, daemon=True)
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
        self._logger.info(f"Running command: {' '.join(cmd)}")
        
        process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            bufsize=FFMPEG_BUFFER_SIZE,
            **subprocess_kwargs(text=True),
        )
        
        # Watchdog: cancellation, pause/resume and the no-progress timeout. The loop below blocks
        # in readline(), so only another thread can stop an FFmpeg that hangs without output.
        activity = {'last': time.monotonic(), 'timed_out': False}
        self._create_watchdog(process, cancel_event, output_path, pause_event, activity)
        
        time_pattern = re.compile(r"time=(\d+):(\d+):(\d+\.\d+)")
        stderr_lines = []
        last_progress = 0.0
        last_update_time = time.time()
        
        try:
            while True:
                line = process.stderr.readline()
                if line == '' and process.poll() is not None:
                    break
                    
                if line:
                    activity['last'] = time.monotonic()
                    stderr_lines.append(line)
                    if len(stderr_lines) > 50:
                        stderr_lines.pop(0)  # Keep memory bound
                        
                    match = time_pattern.search(line)
                    if match and duration and progress_callback:
                        # Throttle updates to avoid UI redraw lag (max 10 fps)
                        current_time = time.time()
                        if current_time - last_update_time > 0.1:
                            hours, minutes, seconds = match.groups()
                            elapsed = (int(hours) * 3600) + (int(minutes) * 60) + float(seconds)
                            progress = min(100.0, (elapsed / duration) * 100.0)
                            
                            # Only emit if progress moved noticeably to avoid micro-updates
                            if progress >= last_progress + 0.5:
                                progress_callback(progress)
                                last_progress = progress
                                last_update_time = current_time
            
            returncode = process.wait(timeout=FFMPEG_TIMEOUT)
            
            if cancel_event and cancel_event.is_set():
                return False, "Conversão cancelada pelo usuário"

            if activity['timed_out']:
                return False, (
                    f"{STALL_TIMEOUT_MESSAGE}: FFmpeg ficou {FFMPEG_STALL_TIMEOUT}s sem progresso"
                )
                
            if returncode != 0:
                error_msg = "".join(stderr_lines[-20:]).strip()
                if "No space left on device" in error_msg:
                    return False, f"{DISK_FULL_MESSAGE}: {output_path}"
                # Classify error for retry engine
                if "Error while decoding" in error_msg or "Invalid data found" in error_msg:
                    error_msg = "CORRUPTION_DETECTED|" + error_msg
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
    
    # Audio codecs that can be placed in an MP4 container without re-encoding
    MP4_COPYABLE_AUDIO = {'aac', 'mp3', 'ac3', 'eac3', 'alac', 'opus'}

    @staticmethod
    def _first_stream(info: Dict, codec_type: str) -> Optional[Dict]:
        for stream in info.get('streams', []):
            if stream.get('codec_type') == codec_type:
                return stream
        return None

    @staticmethod
    def _info_duration(info: Dict) -> Optional[float]:
        try:
            return float(info['format']['duration'])
        except (KeyError, TypeError, ValueError):
            return None

    # Codec aliases that mean the same encoder family
    _CODEC_ALIASES = {
        'h264': 'h264', 'avc': 'h264', 'libx264': 'h264', 'x264': 'h264',
        'hevc': 'hevc', 'h265': 'hevc', 'libx265': 'hevc', 'x265': 'hevc',
    }

    @classmethod
    def _normalize_codec(cls, codec: str) -> str:
        return cls._CODEC_ALIASES.get(str(codec).strip().lower(), str(codec).strip().lower())

    @staticmethod
    def _stream_fps(video_stream: Optional[Dict]) -> Optional[float]:
        """Frame rate of the source, or None when the file does not say.

        DVR streams often carry two different values (e.g. r_frame_rate 20, avg 10); the
        highest plausible one is used, so the app never *lowers* the rate by accident.
        """
        if not video_stream:
            return None
        rates = []
        for key in ('r_frame_rate', 'avg_frame_rate'):
            value = video_stream.get(key)
            try:
                num, _, den = str(value).partition('/')
                rate = float(num) / float(den or 1)
            except (TypeError, ValueError, ZeroDivisionError):
                continue
            if 0 < rate <= 1000:
                rates.append(rate)
        return max(rates) if rates else None

    @classmethod
    def _can_stream_copy(
        cls,
        input_path: str,
        output_path: str,
        video_stream: Optional[Dict],
        codec_video: str,
        resolution: Optional[str],
    ) -> bool:
        """True when the video can go into the MP4 as-is (remux, no re-encode).

        Only when the source is already in the codec that was asked for. A `.dav` in H.265
        used to be copied even when H.264 was requested: it produced an MP4 that Windows
        refuses to play without a paid HEVC codec, so it is re-encoded instead.
        """
        if not video_stream or resolution or not output_path.lower().endswith('.mp4'):
            return False
        source = cls._normalize_codec(video_stream.get('codec_name', ''))
        return source in ('h264', 'hevc') and source == cls._normalize_codec(codec_video)

    def _build_copy_command(
        self,
        input_path: str,
        output_path: str,
        video_stream: Dict,
        audio_stream: Optional[Dict],
        bitrate_audio: str,
    ) -> list:
        """Remux: copy video, copy audio when MP4-compatible, else only re-encode the audio"""
        # Tolerate DVR files with missing/odd timestamps
        cmd = [FFMPEG_EXECUTABLE, '-loglevel', FFMPEG_LOG_LEVEL, '-y',
               '-fflags', '+genpts+igndts', '-i', input_path,
               '-map', '0:v:0', '-map', '0:a:0?', '-c:v', 'copy']
        if video_stream.get('codec_name') == 'hevc':
            cmd.extend(['-tag:v', 'hvc1'])  # needed by Apple/most players for HEVC in MP4
        if audio_stream and audio_stream.get('codec_name') not in self.MP4_COPYABLE_AUDIO:
            # e.g. G.711 (pcm_alaw/mulaw) from DVRs: encoding audio is cheap
            cmd.extend(['-c:a', 'aac', '-b:a', bitrate_audio])
        else:
            cmd.extend(['-c:a', 'copy'])
        cmd.extend(['-avoid_negative_ts', 'make_zero', '-movflags', '+faststart', output_path])
        return cmd

    def _build_encode_command(
        self,
        input_path: str,
        output_path: str,
        vcodec_param: str,
        codec_audio: str,
        bitrate_video: str,
        bitrate_audio: str,
        fps: int,
        resolution: Optional[str],
        gpu_acceleration: Optional[Dict],
        source_fps: Optional[float] = None,
    ) -> list:
        """Full re-encode command (the original, slower path)"""
        cmd = [FFMPEG_EXECUTABLE, '-loglevel', FFMPEG_LOG_LEVEL, '-y']
        # Add tolerance for bad timestamps (CCTV Mode)
        cmd.extend(['-fflags', '+igndts+genpts'])
        cmd.extend(['-i', input_path])
        cmd.extend(['-c:v', vcodec_param])
        cmd.extend(['-b:v', bitrate_video])

        # Only ever lower the frame rate. The UI always asks for 30 fps, and forcing that on
        # CCTV footage recorded at 10 fps duplicates frames: same video, 3x the frames to encode.
        if fps and (source_fps is None or fps < source_fps):
            cmd.extend(['-r', str(fps)])

        if resolution and resolution != 'original':
            cmd.extend(['-s', resolution])

        cmd.extend(['-acodec', gpu_acceleration.get('acodec', codec_audio) if gpu_acceleration else codec_audio])
        cmd.extend(['-b:a', bitrate_audio])

        # Fast preset for GPU if available
        if gpu_acceleration and 'nvenc' in vcodec_param:
            cmd.extend(['-preset', 'p2', '-spatial-aq', '1'])
        elif not gpu_acceleration:
            cmd.extend(['-preset', 'fast'])

        cmd.append(output_path)
        return cmd

    def _copy_output_is_valid(self, output_path: str, source_duration: Optional[float]) -> bool:
        """Sanity check of a remux: output exists and its duration matches the source"""
        path = Path(output_path)
        if not path.exists() or path.stat().st_size == 0:
            return False
        if not source_duration:
            return True
        try:
            out_duration = self._info_duration(self.get_media_info(output_path))
        except Exception:
            return False
        if out_duration is None:
            return False
        return abs(out_duration - source_duration) <= max(2.0, source_duration * 0.1)

    def convert(
        self,
        input_path: str,
        output_path: str,
        codec_video: str = 'h264',
        codec_audio: str = 'aac',
        bitrate_video: str = '5000k',
        bitrate_audio: str = '192k',
        fps: int = 30,
        resolution: Optional[str] = None,
        progress_callback: Optional[Callable[[float], None]] = None,
        gpu_acceleration: Optional[Dict] = None,
        cancel_event: Optional[threading.Event] = None,
        pause_event: Optional[threading.Event] = None,
        **kwargs
    ) -> Tuple[bool, str]:
        """Convert media file"""
        if not Path(input_path).exists():
            raise FileValidationException(f"{INPUT_MISSING_MESSAGE}: {input_path}")
        
        output_path_obj = Path(output_path)
        # The commands below run with -y so that a fallback can replace the partial output of
        # the attempt before it. That is only safe for a file this call created: never start
        # over a file that already exists (another conversion, or the user's own file).
        if output_path_obj.exists():
            return False, f"{OUTPUT_EXISTS_MESSAGE}: {output_path}"
        output_path_obj.parent.mkdir(parents=True, exist_ok=True)
        
        try:
            # One ffprobe call for duration + streams (probing is not free on big files)
            try:
                info = self.get_media_info(input_path)
            except Exception as e:
                self._logger.error(f"Erro ao ler informações da mídia: {e}")
                info = {}
            duration = self._info_duration(info)
            video_stream = self._first_stream(info, 'video')
            audio_stream = self._first_stream(info, 'audio')

            vcodec_param = codec_video
            if gpu_acceleration:
                vcodec_param = gpu_acceleration.get('vcodec', codec_video)

            is_stream_copy = self._can_stream_copy(
                input_path, output_path, video_stream, codec_video, resolution
            )
            if is_stream_copy:
                self._logger.info("Smart Stream Copy habilitado. Ignorando reencode do vídeo.")
                cmd = self._build_copy_command(
                    input_path, str(output_path_obj), video_stream, audio_stream, bitrate_audio
                )
            else:
                cmd = self._build_encode_command(
                    input_path, str(output_path_obj), vcodec_param, codec_audio,
                    bitrate_video, bitrate_audio, fps, resolution, gpu_acceleration,
                    self._stream_fps(video_stream),
                )

            success, message = self._run_ffmpeg_with_progress(
                cmd,
                duration,
                str(output_path_obj),
                progress_callback,
                cancel_event,
                pause_event
            )

            cancelled = bool(cancel_event and cancel_event.is_set())

            # A remux can "succeed" with broken timestamps (typical of DVR files):
            # verify the result and fall back to a real re-encode when it is off.
            if is_stream_copy and success and not self._copy_output_is_valid(
                str(output_path_obj), duration
            ):
                success, message = False, "Remux produziu duração inválida"

            if is_stream_copy and not success and not cancelled and not is_permanent_failure(message):
                self._logger.warning(f"Stream copy falhou ({message}); recodificando")
                cmd = self._build_encode_command(
                    input_path, str(output_path_obj), vcodec_param, codec_audio,
                    bitrate_video, bitrate_audio, fps, resolution, gpu_acceleration,
                    self._stream_fps(video_stream),
                )
                success, message = self._run_ffmpeg_with_progress(
                    cmd,
                    duration,
                    str(output_path_obj),
                    progress_callback,
                    cancel_event,
                    pause_event
                )

            # A hardware encoder can fail at run time (driver, session limit): retry on the CPU
            if (not success and gpu_acceleration and not is_stream_copy
                    and not (cancel_event and cancel_event.is_set())
                    and not is_permanent_failure(message)):
                self._logger.warning(f"Encoder de GPU falhou ({message}); recodificando na CPU")
                cmd = self._build_encode_command(
                    input_path, str(output_path_obj), codec_video, codec_audio,
                    bitrate_video, bitrate_audio, fps, resolution, None,
                    self._stream_fps(video_stream),
                )
                success, message = self._run_ffmpeg_with_progress(
                    cmd,
                    duration,
                    str(output_path_obj),
                    progress_callback,
                    cancel_event,
                    pause_event
                )

            # Fallback for .dav if needed and not cancelled
            if (not success and input_path.lower().endswith('.dav')
                    and not (cancel_event and cancel_event.is_set())
                    and not is_permanent_failure(message)):
                self._logger.warning("Falha na conversão DAV, tentando fallback re-encode seguro")
                fallback_cmd = [
                    FFMPEG_EXECUTABLE, '-loglevel', FFMPEG_LOG_LEVEL, '-y',
                    '-fflags', '+igndts+genpts', '-err_detect', 'ignore_err', '-i', input_path,
                    '-map', '0:v:0', '-map', '0:a?',
                    '-c:v', 'libx264', '-preset', 'ultrafast', '-crf', '28',
                    '-c:a', 'aac', '-b:a', '128k',
                    '-max_muxing_queue_size', '1024',
                    str(output_path_obj),
                ]
                success, message = self._run_ffmpeg_with_progress(
                    fallback_cmd,
                    duration,
                    str(output_path_obj),
                    progress_callback,
                    cancel_event,
                    pause_event
                )
            
            if success:
                if not output_path_obj.exists() or output_path_obj.stat().st_size == 0:
                    success, message = False, "Arquivo de saída não foi criado"

            if not success:
                # Also lets a retry of this task start again: the file did not exist before
                self._discard_partial_output(output_path_obj)

            return success, message
        
        except Exception as e:
            self._logger.error(f"Erro na conversão: {e}")
            self._discard_partial_output(output_path_obj)
            return False, f"Erro: {str(e)}"

    def _discard_partial_output(self, output_path: Path) -> None:
        """Delete the incomplete output of a failed or cancelled conversion"""
        try:
            if output_path.exists():
                output_path.unlink()
                self._logger.info(f"Arquivo parcial removido: {output_path}")
        except OSError as e:
            self._logger.warning(f"Não foi possível remover o arquivo parcial {output_path}: {e}")
