import ctypes
import ctranslate2

for library in ("libcublas.so.12", "libcudnn.so.9"):
    ctypes.CDLL(library)
if ctranslate2.get_cuda_device_count() < 1:
    raise RuntimeError("No compatible CUDA GPU found. Check the NVIDIA driver and WSL GPU support.")
print("CUDA libraries loaded and NVIDIA GPU detected.")
PY

# Use the model selected in translate_video.py. Reuse an existing cache.
"$PYTHON" - <<'PY'
from pathlib import Path
from faster_whisper.utils import download_model
from huggingface_hub import snapshot_download
from translate_video import FILE_NAME, MODEL

video = Path(FILE_NAME).expanduser()
if not video.is_file():
    raise FileNotFoundError(f"Video not found: {video}")

try:
    cache = Path(download_model(MODEL, local_files_only=True))
    if not all((cache / name).is_file()
               for name in ("config.json", "model.bin", "tokenizer.json")):
        raise FileNotFoundError("Incomplete model cache")
except (FileNotFoundError, OSError, ValueError):
    print(f"Downloading model {MODEL}; this is normally a one-time download.", flush=True)
    if MODEL == "large-v3":
        # The standard Hugging Face downloader displays download progress.
        files = ["config.json", "preprocessor_config.json", "model.bin",
                 "tokenizer.json", "vocabulary.*"]
        snapshot_download("Systran/faster-whisper-large-v3", allow_patterns=files)
    else:
        download_model(MODEL)
else:
    print(f"Using cached model: {MODEL}")
PY