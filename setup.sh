#!/usr/bin/env bash

set -euo pipefail

# Navigate to the project root.
cd "$(dirname "$(realpath "$0")")"

PROJECT_DIR="$PWD"
VENV_DIR="$PROJECT_DIR/.venv"
PYTHON="$VENV_DIR/bin/python"

echo "Setting up SubtitlesNow..."

# Install system dependencies.
sudo apt-get update
sudo apt-get install -y \
    python3 \
    python3-venv \
    ffmpeg \
    libxcb-cursor0 \
    libgl1 \
    libxkbcommon-x11-0

# Create an isolated Python environment.
if [ ! -x "$PYTHON" ]; then
    echo "Creating Python virtual environment..."
    python3 -m venv "$VENV_DIR"
fi

# Install Python dependencies.
echo "Installing Python dependencies..."

"$PYTHON" -m pip install --upgrade pip setuptools wheel
"$PYTHON" -m pip install -r requirements.txt

# Install GPU libraries if an NVIDIA GPU is available.
if command -v nvidia-smi >/dev/null 2>&1 && nvidia-smi -L >/dev/null 2>&1; then
    echo "NVIDIA GPU detected."

    "$PYTHON" -m pip install \
        nvidia-cublas-cu12 \
        "nvidia-cudnn-cu12>=9,<10"
else
    echo "No NVIDIA GPU detected. CPU inference will be available."
fi

# Create an environment activation script.
cat > "$VENV_DIR/activate_subtitlesnow.sh" <<'BASH'
#!/usr/bin/env bash

VENV_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

source "$VENV_DIR/bin/activate"

CUDA_LIB_DIRS="$(python - <<'PY'
import site
from pathlib import Path

directories = []

for path in site.getsitepackages():
    nvidia = Path(path) / "nvidia"

    if nvidia.is_dir():
        directories.extend(
            str(directory)
            for directory in nvidia.glob("*/lib")
            if directory.is_dir()
        )

print(":".join(directories))
PY
)"

if [ -n "$CUDA_LIB_DIRS" ]; then
    export LD_LIBRARY_PATH="$CUDA_LIB_DIRS${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
fi
BASH

# Download the default Whisper model if necessary.
echo "Checking Whisper large-v3 model..."

"$PYTHON" - <<'PY'
from pathlib import Path
from faster_whisper.utils import download_model
from huggingface_hub import snapshot_download

MODEL = "large-v3"

try:
    cache = Path(download_model(MODEL, local_files_only=True))

    if not all(
        (cache / name).is_file()
        for name in ("config.json", "model.bin", "tokenizer.json")
    ):
        raise FileNotFoundError("Incomplete model cache")

    print(f"Using cached model: {MODEL}")

except (FileNotFoundError, OSError, ValueError):
    print(f"Downloading model: {MODEL}", flush=True)

    snapshot_download(
        "Systran/faster-whisper-large-v3",
        allow_patterns=[
            "config.json",
            "preprocessor_config.json",
            "model.bin",
            "tokenizer.json",
            "vocabulary.*"
        ],
        token=False
    )
PY

echo ""
echo "SubtitlesNow setup completed successfully."
echo ""
echo "Activate the environment:"
echo "  source .venv/activate_subtitlesnow.sh"
echo ""
echo "Launch the application:"
echo "  python app.py"