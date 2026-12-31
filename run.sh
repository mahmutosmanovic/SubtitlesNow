#!/usr/bin/env bash
set -euo pipefail

project_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"

if [[ -n "${VIRTUAL_ENV:-}" || -n "${CONDA_PREFIX:-}" ]]; then
    python_bin=python3
elif [[ -x "$project_dir/.venv/bin/python" ]]; then
    python_bin="$project_dir/.venv/bin/python"
else
    python_bin=python3
fi

cuda_lib_dirs="$("$python_bin" - <<'PY'
import os
import sysconfig
from pathlib import Path

nvidia_dir = Path(sysconfig.get_path("purelib")) / "nvidia"
library_dirs = (nvidia_dir / "cublas" / "lib", nvidia_dir / "cudnn" / "lib")
print(os.pathsep.join(str(path) for path in library_dirs if path.is_dir()))
PY
)"

if [[ -n "$cuda_lib_dirs" ]]; then
    export LD_LIBRARY_PATH="$cuda_lib_dirs${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
fi

cd -- "$project_dir"
exec "$python_bin" app.py "$@"
