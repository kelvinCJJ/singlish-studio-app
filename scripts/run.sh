#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ ! -x .venv/bin/python ]]; then
  echo "Python environment is missing. Run pnpm run setup first." >&2
  exit 1
fi
export HF_HOME="$PWD/models/huggingface"
export NEMO_SPEECH_MODEL_DIR="$PWD/models/nemo"
export NUMBA_CACHE_DIR="$PWD/models/numba"
export PYTORCH_ENABLE_MPS_FALLBACK=1
exec .venv/bin/python -m uvicorn server:app --host 127.0.0.1 --port 8765
