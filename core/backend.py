"""Local speech translation and video rendering, independent of the GUI."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import os
import shutil
import subprocess
import tempfile
from typing import Callable

import numpy as np


class CancelledError(Exception):
    """The user cancelled the active job."""


@dataclass(frozen=True)
class Settings:
    video: Path
    source_language: str | None = "ar"
    target_language: str = "en"  # "source" means transcription
    model: str = "large-v3"
    device: str = "auto"
    compute_type: str = "auto"
    beam_size: int = 5
    batch_size: int = 16
    font_size: int = 22
    video_quality: int = 28
    text_color: str = "#FFFFFF"
    background_color: str = "#000000"
    output_directory: Path | None = None
    overwrite: bool = False


@dataclass(frozen=True)
class Result:
    subtitles: Path
    video: Path
    language: str
    device: str


@dataclass(frozen=True)
class DeviceInfo:
    cuda_count: int
    cuda_types: tuple[str, ...]
    detail: str = ""

    @property
    def cuda_available(self) -> bool:
        return self.cuda_count > 0 and bool(self.cuda_types)


def detect_device() -> DeviceInfo:
    try:
        import ctranslate2
        count = ctranslate2.get_cuda_device_count()
        types = tuple(sorted(ctranslate2.get_supported_compute_types("cuda"))) if count else ()
        return DeviceInfo(count, types)
    except Exception as exc:
        return DeviceInfo(0, (), str(exc))


def resolve_device(settings: Settings) -> tuple[str, str]:
    info = detect_device()
    device = settings.device
    if device == "auto":
        device = "cuda" if info.cuda_available else "cpu"
    if device == "cuda" and not info.cuda_available:
        raise RuntimeError("CUDA is unavailable. Check your NVIDIA driver and CUDA libraries, or select CPU.")
    compute = settings.compute_type
    if compute == "auto":
        compute = "float16" if device == "cuda" else "int8"
    if device == "cuda" and compute not in info.cuda_types:
        raise RuntimeError(f"CUDA does not support {compute} on this system.")
    if device == "cpu" and compute in ("float16", "int8_float16"):
        raise ValueError("Select Auto, INT8 or FP32 precision for CPU inference.")
    return device, compute


def timestamp(seconds: float) -> str:
    ms = max(0, round(seconds * 1000))
    return f"{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}"


def hex_to_ass(color: str) -> str:
    rgb = color.removeprefix("#").upper()
    if len(rgb) != 6 or any(c not in "0123456789ABCDEF" for c in rgb):
        raise ValueError(f"Invalid hex color: {color}. Use #RRGGBB.")
    return f"&H00{rgb[4:6]}{rgb[2:4]}{rgb[:2]}"


def output_paths(settings: Settings) -> tuple[Path, Path]:
    directory = (settings.output_directory or settings.video.parent).expanduser().resolve()
    suffix = "en" if settings.target_language == "en" else settings.source_language or "source"
    stem = f"{settings.video.stem}_{suffix}"
    return directory / f"{stem}.srt", directory / f"{stem}.mp4"


def _check_cancel(cancelled: Callable[[], bool]) -> None:
    if cancelled():
        raise CancelledError()


def _terminate(process: subprocess.Popen) -> None:
    if process.poll() is not None:
        return
    process.terminate()
    try:
        process.wait(timeout=3)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait()


def _get_video_duration(video: Path, fallback: float) -> float:
    try:
        value = float(subprocess.check_output(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "default=noprint_wrappers=1:nokey=1", str(video)],
            text=True, stderr=subprocess.DEVNULL
        ).strip())
        return value if 0 < value < float("inf") else fallback
    except (OSError, ValueError, subprocess.CalledProcessError):
        return fallback


def _extract_audio(video: Path, cancelled: Callable[[], bool]) -> np.ndarray:
    command = ["ffmpeg", "-v", "error", "-nostdin", "-i", str(video),
               "-map", "0:a:0", "-vn", "-ac", "1", "-ar", "16000",
               "-f", "f32le", "pipe:1"]
    with subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE) as process:
        try:
            while True:
                _check_cancel(cancelled)
                try:
                    raw, errors = process.communicate(timeout=0.25)
                    break
                except subprocess.TimeoutExpired:
                    continue
        except BaseException:
            _terminate(process)
            raise
        if process.returncode:
            raise RuntimeError("FFmpeg could not extract video audio.\n" + errors.decode(errors="replace").strip())
    audio = np.frombuffer(raw, dtype="<f4").copy()
    if not len(audio):
        raise RuntimeError("No audio samples found.")
    return audio


# The official CTranslate2 conversions of the multilingual Whisper models.
_MODELS = {
    "large-v3": "Systran/faster-whisper-large-v3",
    "medium": "Systran/faster-whisper-medium",
    "small": "Systran/faster-whisper-small",
    "base": "Systran/faster-whisper-base",
    "tiny": "Systran/faster-whisper-tiny",
}
_MODEL_FILES = ["config.json", "preprocessor_config.json", "model.bin",
                "tokenizer.json", "vocabulary.*"]


def _get_model_path(model: str, status: Callable[[str], None]) -> Path:
    from huggingface_hub import snapshot_download
    from faster_whisper.utils import download_model

    try:
        path = Path(download_model(model, local_files_only=True))
        if not all((path / name).is_file()
                   for name in ("config.json", "model.bin", "tokenizer.json")):
            raise FileNotFoundError("Incomplete model cache")
        status(f"Using cached {model} model.")
        return path
    except Exception:
        if model not in _MODELS:
            raise ValueError(f"Unsupported model: {model}")

    status(f"Downloading {model}. This is usually a one-time download.")
    repo = _MODELS[model]
    try:
        return Path(snapshot_download(repo, allow_patterns=_MODEL_FILES))
    except Exception as exc:
        # An expired saved token must not block a public model.
        if getattr(getattr(exc, "response", None), "status_code", None) == 401:
            return Path(snapshot_download(repo, allow_patterns=_MODEL_FILES, token=False))
        raise


def _encode(
    command: list[str], cwd: Path, duration: float,
    progress: Callable[[str, float], None], cancelled: Callable[[], bool]
) -> tuple[int, str]:
    command = [command[0], "-hide_banner", "-loglevel", "error",
               "-nostats", "-nostdin", "-progress", "pipe:1", *command[1:]]
    _check_cancel(cancelled)
    progress("encoding", 0.0)
    # A temporary error log avoids a blocked stderr pipe.
    with tempfile.TemporaryFile() as errors:
        with subprocess.Popen(command, cwd=cwd, stdout=subprocess.PIPE,
                              stderr=errors, text=True, bufsize=1) as process:
            try:
                for line in process.stdout:
                    _check_cancel(cancelled)
                    key, _, value = line.strip().partition("=")
                    if key == "out_time_us":
                        try:
                            seconds = int(value) / 1_000_000
                        except ValueError:
                            continue
                        progress("encoding", min(1.0, max(0.0, seconds / duration)))
                _check_cancel(cancelled)
                code = process.wait()
            except BaseException:
                _terminate(process)
                raise
        errors.seek(0)
        error_text = errors.read().decode(errors="replace").strip()
    if code == 0:
        progress("encoding", 1.0)
    return code, error_text


def run_translation(
    settings: Settings,
    progress: Callable[[str, float], None] = lambda *_: None,
    status: Callable[[str], None] = lambda *_: None,
    cancelled: Callable[[], bool] = lambda: False,
) -> Result:
    """Perform the complete local pipeline and send thread-safe callbacks."""
    video = settings.video.expanduser().resolve()
    if not video.is_file():
        raise FileNotFoundError(video)
    if not shutil.which("ffmpeg"):
        raise RuntimeError("FFmpeg is missing from PATH. Install it before running SubtitlesNow.")
    if settings.batch_size < 1 or settings.beam_size < 1:
        raise ValueError("Batch size and beam size must be at least 1.")
    if settings.font_size < 1:
        raise ValueError("Font size must be positive.")
    if settings.target_language not in ("en", "source"):
        raise ValueError("Whisper translates into English or transcribes in the source language.")
    text_color = hex_to_ass(settings.text_color)
    background_color = hex_to_ass(settings.background_color)
    srt, output = output_paths(settings)
    if output == video:
        raise ValueError("The output must be different from the source video.")
    srt.parent.mkdir(parents=True, exist_ok=True)
    if not settings.overwrite and (srt.exists() or output.exists()):
        raise FileExistsError("Output already exists. Confirm replacement or select a different output folder.")

    device, compute = resolve_device(settings)
    task = "transcribe" if settings.target_language == "source" or settings.source_language == "en" else "translate"
    _check_cancel(cancelled)
    progress("translation", -1.0)
    status("Extracting audio with FFmpeg…")
    audio = _extract_audio(video, cancelled)
    duration = len(audio) / 16000
    video_duration = _get_video_duration(video, duration)
    _check_cancel(cancelled)

    from faster_whisper import WhisperModel, BatchedInferencePipeline

    model_path = _get_model_path(settings.model, status)
    _check_cancel(cancelled)
    status(f"Loading {settings.model} on {device.upper()} ({compute})…")
    model = WhisperModel(str(model_path), device=device, compute_type=compute, local_files_only=True)
    _check_cancel(cancelled)
    status("Translating audio…" if task == "translate" else "Transcribing audio…")
    progress("translation", 0.0)

    common = dict(language=settings.source_language, task=task, beam_size=settings.beam_size)
    if settings.batch_size > 1:
        batched = BatchedInferencePipeline(model=model)
        segments, info = batched.transcribe(audio, **common, batch_size=settings.batch_size,
                                            without_timestamps=False, vad_filter=True)
    else:
        segments, info = model.transcribe(audio, **common)

    # Work in a safe temporary directory and never modify the original video.
    with tempfile.TemporaryDirectory(prefix=".subtitlesnow-", dir=srt.parent) as tmp:
        tmp = Path(tmp)
        captions = tmp / "captions.srt"
        rendered = tmp / "rendered.mp4"
        count = 0
        last_progress = 0.0
        with captions.open("w", encoding="utf-8") as file:
            for segment in segments:
                _check_cancel(cancelled)
                text = segment.text.strip()
                if text:
                    count += 1
                    file.write(f"{count}\n{timestamp(segment.start)} --> "
                               f"{timestamp(segment.end)}\n{text}\n\n")
                last_progress = max(last_progress, min(1.0, segment.end / duration))
                progress("translation", last_progress)
        _check_cancel(cancelled)
        if not count:
            raise RuntimeError("No subtitles generated. Check that the selected audio track contains speech.")
        progress("translation", 1.0)

        # Keep the SRT available even if video export fails.
        if srt.exists() and not settings.overwrite:
            raise FileExistsError(srt)
        shutil.copyfile(captions, srt)

        style = (f"FontSize={settings.font_size},PrimaryColour={text_color},"
                 f"OutlineColour={background_color},BackColour={background_color},"
                 "BorderStyle=4,Outline=0,Shadow=4")
        base = ["ffmpeg", "-y", "-i", str(video), "-map", "0:v:0", "-map", "0:a:0",
                "-vf", f"subtitles=captions.srt:force_style='{style}'",
                "-c:a", "aac", "-b:a", "192k"]

        status("Encoding video with NVENC…")

        code, error = _encode(
            base + [
                "-c:v", "h264_nvenc",
                "-rc", "vbr",
                "-cq", str(settings.video_quality),
                "-b:v", "0",
                str(rendered)
            ],
            tmp, video_duration, progress, cancelled
        )

        if code:
            status("NVENC unavailable. Retrying with CPU encoding…")

            code, cpu_error = _encode(
                base + [
                    "-c:v", "libx264",
                    "-crf", str(settings.video_quality),
                    "-preset", "fast",
                    str(rendered)
                ],
                tmp, video_duration, progress, cancelled
            )

            if code:
                raise RuntimeError(
                    "FFmpeg video encoding failed.\n"
                    + (cpu_error or error or f"Exit code {code}")
                )
            
        _check_cancel(cancelled)
        if not rendered.is_file() or rendered.stat().st_size == 0:
            raise RuntimeError("FFmpeg reported success but the video was not created.")
        if output.exists() and not settings.overwrite:
            raise FileExistsError(output)
        os.replace(rendered, output)

    progress("encoding", 1.0)
    status("Finished.")
    return Result(srt, output, getattr(info, "language", settings.source_language or "unknown"), device)
