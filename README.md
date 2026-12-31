# SubtitlesNow

SubtitlesNow is a desktop application for automatically generating subtitles
for videos using local AI models. It supports translation into English and
transcription in the original spoken language.

All video and audio processing takes place locally on your computer, without
requiring external APIs or subscriptions.

## Features

![Application](assets/app.png)

- Automatic speech recognition and language detection.
- Translation into English using Faster-Whisper.
- Original-language transcription.
- NVIDIA GPU acceleration and CPU inference support.
- Customizable subtitle text color, background color, and font size.
- Configurable model, batch size, beam size, and numerical precision.
- Five video quality presets to control compression and output file size.
- Drag-and-drop video selection.
- Separate translation and video encoding progress indicators.
- Automatic organization of outputs into timestamped folders.
- Subtitle export in both SRT and MP4 formats.
- Offline processing after the necessary models have been downloaded.

## Installation

### Linux / WSL

Clone the repository:

```bash
git clone https://github.com/mahmutosmanovic/SubtitlesNow.git
cd SubtitlesNow
```

Run the setup script:

```bash
bash setup.sh
```

The setup script:

- Installs the required system dependencies.
- Creates an isolated Python virtual environment.
- Installs the required Python packages.
- Installs CUDA runtime libraries when an NVIDIA GPU is detected.
- Configures the CUDA library search paths.
- Downloads the default Whisper large-v3 model if it is not already cached.

The setup script does not launch the application. Setup only needs to be
performed once unless dependencies need to be updated.

A compatible NVIDIA driver is required for GPU acceleration.
For graphical applications running through WSL, WSLg is required.

### Launching SubtitlesNow

From the repository folder, run:

```bash
bash run.sh
```

The launcher uses the active Conda or Python virtual environment. With no
active environment, it uses the project's `.venv` if present, or `python3`
from your shell's PATH. If the selected environment contains NVIDIA's pip
packages for cuBLAS and cuDNN, the launcher adds their library directories
to the application's search path before starting it.

### Existing Python Environment

If the required system dependencies are installed, activate your existing
environment and run:

```bash
python3 -m pip install -r requirements.txt
bash run.sh
```

GPU inference requires compatible CUDA runtime libraries in addition to
the Python requirements.

## Usage

1. Select or drag and drop a video into the application.
2. Select the source language or enable automatic language detection.
3. Select English translation or original-language transcription.
4. Customize the subtitle appearance.
5. Adjust the advanced settings if necessary.
6. Select the desired video quality.
7. Optionally select an output directory.
8. Click **Generate subtitles**.
9. Open the generated video or output folder.

## Default Settings

| Parameter | Default |
|-----------|---------|
| Source language | Arabic |
| Target language | English |
| Whisper model | large-v3 |
| Batch size | 16 |
| Beam size | 5 |
| Font size | 22 |
| Text color | #FFFFFF |
| Background color | #000000 |
| Device | Auto |
| Precision | Auto |
| Video quality | Moderate |

Automatic device selection prioritizes NVIDIA CUDA when available and
selects CPU otherwise.

Automatic precision selects FP16 on CUDA and INT8 on CPU.

## Video Quality

The video quality setting controls the compression and visual fidelity of
the exported video.

| Preset | CQ / CRF |
|--------|----------|
| Very High | 15 |
| Good | 23 |
| Moderate | 28 |
| Low | 32 |
| Very Low | 40 |

Moderate is the default setting.

Lower numerical values generally preserve more visual detail but produce
larger files. Higher values increase compression and generally reduce
file size.

NVIDIA NVENC uses CQ, while CPU-based H.264 encoding uses CRF. The same
numerical value may produce different results between the two encoders.

Video quality does not affect subtitle translation accuracy.

## Supported Video Formats

- MP4
- MOV
- MKV
- WebM
- AVI
- M4V
- WMV
- TS

## Whisper Models

The application supports the following multilingual Whisper models:

- large-v3
- medium
- small
- base
- tiny

The default large-v3 model is downloaded during initial setup.

Other models are downloaded automatically when selected for the first time.
All downloaded models are cached locally and reused during subsequent sessions.

An internet connection is required to download dependencies and models.
Once the necessary resources have been cached, subtitle generation can
operate offline.

Larger models generally offer better recognition accuracy but require
more computational resources and memory.

## Output Organization

Each translation creates a dedicated output folder named after the original
video, followed by the current date and time with millisecond precision.

For example:

```text
videos/
├── lecture.mp4
└── lecture_date_2026-12-19_time_14-30-45-123/
    ├── lecture_en.mp4
    └── lecture_en.srt
```

The generated files include:

- An MP4 video with burned-in subtitles.
- An SRT file containing the timestamped subtitles.

Output folders are created alongside the original video by default, unless
another output directory is selected.

The original video remains unchanged.

## Processing Pipeline

1. Extract audio from the source video using FFmpeg.
2. Load the selected Faster-Whisper model.
3. Recognize, transcribe, or translate the extracted audio.
4. Generate timestamped subtitles in SRT format.
5. Render the subtitles onto the video frames.
6. Encode the resulting video using NVIDIA NVENC or CPU-based H.264 encoding.
7. Save the generated video and subtitles in the timestamped output folder.

## Project Structure

```text
SubtitlesNow/
├── app.py
├── core/
│   ├── __init__.py
│   ├── backend.py
│   └── translation_worker.py
├── ui/
│   ├── __init__.py
│   ├── main_window.py
│   ├── theme.py
│   ├── ui_common.py
│   ├── ui_layout.py
│   └── widgets.py
├── assets/
├── tests/
│   ├── test_backend.py
│   └── test_gui.py
├── videos/
├── check_whisper.py
├── requirements.txt
├── setup.sh
├── LICENSE
└── README.md
```

| File | Responsibility |
|------|----------------|
| `app.py` | Application entry point |
| `core/backend.py` | Audio extraction, inference, and video encoding |
| `core/translation_worker.py` | Background translation and cancellation |
| `ui/main_window.py` | Application state and interaction logic |
| `ui/theme.py` | Visual appearance and styling |
| `ui/ui_common.py` | Shared constants and language definitions |
| `ui/ui_layout.py` | Interface layout |
| `ui/widgets.py` | Reusable interface components |
| `assets/` | Interface icons and graphical resources |
| `tests/` | Automated backend and GUI tests |
| `requirements.txt` | Python dependencies |
| `setup.sh` | Dependency installation and environment setup |
| `videos/` | Optional directory for storing videos |

## Technologies

| Technology | Purpose |
|------------|---------|
| Python | Application development |
| PySide6 | Desktop graphical interface |
| Faster-Whisper | Speech recognition and translation |
| CTranslate2 | Optimized model inference |
| FFmpeg | Audio extraction, subtitle rendering, and video encoding |
| NVIDIA CUDA | GPU-accelerated inference |
| NVIDIA NVENC | Hardware-accelerated video encoding |

## Testing

Activate the project environment:

```bash
source .venv/activate_subtitlesnow.sh
```

Run all automated tests:

```bash
python -m unittest discover -s tests -v
```

For headless GUI testing:

```bash
QT_QPA_PLATFORM=offscreen python -m unittest discover -s tests -v
```

The tests cover subtitle formatting, output paths, video quality settings,
video export, cancellation, GUI interactions, and timestamped output folders.

## Privacy

SubtitlesNow processes videos and audio locally. Input videos, audio recordings,
and generated subtitles are not sent to external translation services.

Internet access is required only when downloading dependencies and AI models
that are not already available locally.

## License

See the [LICENSE](LICENSE) file for licensing information.