from pathlib import Path
import shutil
import subprocess
import tempfile

import numpy as np
from tqdm import tqdm
from faster_whisper import WhisperModel, BatchedInferencePipeline

# Configuration
FILE_NAME = "v1.mp4"
SOURCE_LANGUAGE = "ar"
TARGET_LANGUAGE = "en"
MODEL = "large-v3"
DEVICE = "cuda"
COMPUTE_TYPE = "float16"
BEAM_SIZE = 5
BATCH_SIZE = 16
FONT_SIZE = 22
TEXT_COLOR = "#FFFFFF"
BACKGROUND_COLOR = "#000000"

PROGRESS_FORMAT = (
    "{desc}: {percentage:3.0f}%|{bar}| "
    "{n:.0f}/{total:.0f}s [{elapsed}<{remaining}, {rate_fmt}]"
)


def timestamp(seconds):
    ms = max(0, round(seconds * 1000))
    return f"{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}"


def hex_to_ass(color):
    # Convert #RRGGBB to ASS's fully opaque &H00BBGGRR format.
    rgb = color.removeprefix("#").upper()

    if len(rgb) != 6 or any(c not in "0123456789ABCDEF" for c in rgb):
        raise ValueError(f"Invalid hex color: {color}. Use #RRGGBB.")

    return f"&H00{rgb[4:6]}{rgb[2:4]}{rgb[0:2]}"


def get_video_duration(video, fallback):
    # Use the actual container duration for encoding progress.
    try:
        value = float(subprocess.check_output(
            [
                "ffprobe", "-v", "error",
                "-show_entries", "format=duration",
                "-of", "default=noprint_wrappers=1:nokey=1",
                str(video)
            ],
            text=True,
            stderr=subprocess.DEVNULL
        ).strip())

        return value if 0 < value < float("inf") else fallback

    except (OSError, ValueError, subprocess.CalledProcessError):
        return fallback


def encode_with_progress(command, duration, cwd):
    # Suppress FFmpeg's normal logs and read its progress timestamps.
    command = [
        command[0],
        "-hide_banner", "-loglevel", "error",
        "-nostats", "-nostdin",
        "-progress", "pipe:1",
        *command[1:]
    ]

    with subprocess.Popen(
        command,
        cwd=cwd,
        stdout=subprocess.PIPE,
        text=True,
        bufsize=1
    ) as process, tqdm(
        total=duration,
        unit="video-s",
        desc="Encoding video",
        dynamic_ncols=True,
        bar_format=PROGRESS_FORMAT
    ) as bar:

        for line in process.stdout:
            key, _, value = line.strip().partition("=")

            if key == "out_time_us":
                try:
                    seconds = int(value) / 1_000_000
                except ValueError:
                    continue

                bar.update(max(0, min(duration, seconds) - bar.n))

        result = process.wait()

        if result == 0:
            bar.update(max(0, duration - bar.n))

    return result


def main():
    video = (Path(__file__).resolve().parent / FILE_NAME).resolve()

    if not video.is_file():
        raise FileNotFoundError(video)

    if not shutil.which("ffmpeg"):
        raise RuntimeError("FFmpeg is not installed or not on PATH.")

    if BATCH_SIZE < 1:
        raise ValueError("BATCH_SIZE must be at least 1.")

    text_color = hex_to_ass(TEXT_COLOR)
    background_color = hex_to_ass(BACKGROUND_COLOR)

    if TARGET_LANGUAGE == SOURCE_LANGUAGE and SOURCE_LANGUAGE is not None:
        task = "transcribe"
    elif TARGET_LANGUAGE == "en":
        task = "translate"
    else:
        raise ValueError(
            "Whisper only translates into English; "
            "for transcription, set both languages equal."
        )

    srt = video.with_name(f"{video.stem}_{TARGET_LANGUAGE}.srt")
    output = video.with_name(f"{video.stem}_{TARGET_LANGUAGE}.mp4")

    print("Extracting audio with FFmpeg...", flush=True)

    raw = subprocess.check_output([
        "ffmpeg", "-v", "error",
        "-i", str(video),
        "-map", "0:a:0",
        "-vn",
        "-ac", "1",
        "-ar", "16000",
        "-f", "f32le",
        "pipe:1"
    ])

    audio = np.frombuffer(raw, dtype="<f4").copy()
    duration = len(audio) / 16000

    if not duration:
        raise RuntimeError("No audio samples found.")

    print("Loading cached Whisper model...", flush=True)

    model = WhisperModel(
        MODEL,
        device=DEVICE,
        compute_type=COMPUTE_TYPE,
        local_files_only=True
    )

    # Batch multiple audio chunks on the GPU.
    # Set BATCH_SIZE = 1 to use standard sequential decoding.
    if BATCH_SIZE > 1:
        print(f"Processing audio (batch size: {BATCH_SIZE})...", flush=True)

        batched_model = BatchedInferencePipeline(model=model)

        segments, info = batched_model.transcribe(
            audio,
            language=SOURCE_LANGUAGE,
            task=task,
            beam_size=BEAM_SIZE,
            batch_size=BATCH_SIZE,
            without_timestamps=False,
            vad_filter=True
        )
    else:
        print("Processing audio (sequential)...", flush=True)

        segments, info = model.transcribe(
            audio,
            language=SOURCE_LANGUAGE,
            task=task,
            beam_size=BEAM_SIZE
        )

    count = 0

    with srt.open("w", encoding="utf-8") as f, tqdm(
        total=duration,
        unit="audio-s",
        desc="Translating audio",
        dynamic_ncols=True,
        bar_format=PROGRESS_FORMAT
    ) as bar:

        for segment in segments:
            text = segment.text.strip()

            if text:
                count += 1
                f.write(
                    f"{count}\n"
                    f"{timestamp(segment.start)} --> "
                    f"{timestamp(segment.end)}\n"
                    f"{text}\n\n"
                )
                f.flush()

            bar.update(max(0, min(duration, segment.end) - bar.n))

        bar.update(max(0, duration - bar.n))

    if not count:
        raise RuntimeError("No subtitles generated.")

    print(f"Saved {srt.name}", flush=True)

    # Configurable subtitle colors on a fully opaque rectangle.
    subtitle_style = (
        f"FontSize={FONT_SIZE},"
        f"PrimaryColour={text_color},"
        f"OutlineColour={background_color},"
        f"BackColour={background_color},"
        "BorderStyle=4,"
        "Outline=0,"
        "Shadow=4"
    )

    # Preserve the original audio, encoded as AAC.
    video_duration = get_video_duration(video, duration)

    with tempfile.TemporaryDirectory() as tmp:
        shutil.copyfile(srt, Path(tmp) / "captions.srt")

        base = [
            "ffmpeg", "-y",
            "-i", str(video),
            "-map", "0:v:0",
            "-map", "0:a:0",
            "-vf",
            f"subtitles=captions.srt:force_style='{subtitle_style}'",
            "-c:a", "aac",
            "-b:a", "192k"
        ]

        print("Embedding subtitles with NVENC...", flush=True)

        result = encode_with_progress(
            base + [
                "-c:v", "h264_nvenc",
                "-cq", "19",
                str(output)
            ],
            duration=video_duration,
            cwd=tmp
        )

        if result:
            print("NVENC failed; retrying with CPU encoding...", flush=True)

            result = encode_with_progress(
                base + [
                    "-c:v", "libx264",
                    "-crf", "19",
                    "-preset", "fast",
                    str(output)
                ],
                duration=video_duration,
                cwd=tmp
            )

            if result:
                raise RuntimeError(
                    f"FFmpeg encoding failed (exit code {result})."
                )

    print(f"Finished: {output}", flush=True)


if __name__ == "__main__":
    main()