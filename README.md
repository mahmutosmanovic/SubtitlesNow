# SubtitlesNow — Desktop GUI

Generate English subtitles from foreign-language video or transcribe speech into its
original language, using a local Whisper model. The exported MP4 keeps the source
audio track (AAC) and burns in the selected subtitle style.

## Run with your existing working environment

In the terminal where Faster-Whisper already works (for example, your activated
`msc` environment):

```bash
pip install PySide6
python app.py
```

Keep these files next to each other: `app.py`, `backend.py`, and the `assets` folder.
You can copy them into the same project as your existing `translate_video.py`;
the CLI script can remain unchanged. Your downloaded Hugging Face model cache is
reused automatically.

## Fresh setup on Linux / WSL

Install Python 3, FFmpeg (with libass), and a compatible NVIDIA driver if you
want GPU acceleration. On Ubuntu/WSL:

```bash
sudo apt install python3-venv ffmpeg
bash run_gui.sh
```

The launcher creates an isolated project environment, installs the dependencies,
and sets the CUDA library search paths before the application starts. Subsequent
launches reuse the environment.

The GUI requires a graphical desktop. For Windows with WSL, enable WSLg. If Qt
reports a missing XCB platform dependency, Ubuntu users may need
`sudo apt install libxcb-cursor0 libgl1 libxkbcommon-x11-0`.

Native Windows requires FFmpeg on PATH, compatible NVIDIA drivers, and the CUDA
12/cuDNN 9 libraries accessible to CTranslate2. This source release is focused
on Linux/WSL, not a prebuilt Windows executable.

## Workflow

1. Select or drop a video.
2. Select the spoken language (or Auto-detect) and English translation / original-language transcription.
3. Choose text and background colors in hexadecimal or with the color picker.
4. Adjust batch size, beam size, font size, model, device, and precision if needed.
5. Optionally select an output folder.
6. Generate subtitles. Translation and encoding progress appear separately.
7. Open the resulting video or output folder.

Defaults use large-v3, batch size 16, beam size 5 and font size 22, matching
the working CLI pipeline. Auto device selection prefers CUDA when available
and uses CPU otherwise. Auto precision uses FP16 on CUDA and INT8 on CPU.
Use batch size 1 if you prefer the sequential decoder and its preceding text
context. A large batch may use more VRAM and can change translation results.

The first use of a model downloads it if it is not already cached. Large-v3 is
approximately 3 GB. A Hugging Face account is optional for public models, but
authentication may improve download rate limits. The video itself is processed
locally. There is no API or subscription requirement.

Outputs are saved beside the source video unless another folder is selected.
For English, `video_en.srt` and `video_en.mp4` are generated. For transcription,
the suffix is the selected language code (or `source` if auto-detected).
Existing outputs require confirmation before they are replaced.
The original input video is never overwritten.

NVENC is attempted first and CPU H.264 encoding is used if NVENC fails.
Cancel is cooperative; a currently running model download or GPU batch may need
to finish before cancellation takes effect.

## Project structure

- `app.py` — desktop interface, color preview, file selection and QThread worker
- `backend.py` — Whisper model/cache, audio extraction, translation, FFmpeg and progress
- `assets/` — local, bundled UI icons
- `requirements.txt` — dependencies
- `run_gui.sh` — isolated Linux/WSL bootstrap and launcher
- `tests/` — backend/export and GUI smoke tests

Run tests with `python -m unittest discover -s tests -v`. The tests simulate
Whisper inference and use a real small FFmpeg export when FFmpeg is installed.
For headless GUI testing, set `QT_QPA_PLATFORM=offscreen`.
