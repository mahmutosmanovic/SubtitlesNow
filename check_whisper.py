import time
from faster_whisper import WhisperModel

start = time.perf_counter()

print("Loading Large-v3 onto GPU...", flush=True)

model = WhisperModel(
    "large-v3",
    device="cuda",
    compute_type="float16",
    local_files_only=True
)

print(f"Model loaded in {time.perf_counter() - start:.2f} seconds!")