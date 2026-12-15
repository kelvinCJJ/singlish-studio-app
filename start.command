#!/bin/zsh
cd "$(dirname "$0")"
if [[ ! -x .venv/bin/python ]]; then
  echo "Run pnpm run setup in this folder first."
  exit 1
fi
export HF_HOME="$PWD/models/huggingface"
export NEMO_SPEECH_MODEL_DIR="$PWD/models/nemo"
export PYTORCH_ENABLE_MPS_FALLBACK=1
export NUMBA_CACHE_DIR="$PWD/models/numba"
if ! /usr/bin/curl -fsS http://127.0.0.1:8765/api/health >/dev/null 2>&1; then
  .venv/bin/python -m uvicorn server:app --host 127.0.0.1 --port 8765 &
  STUDIO_SERVER_PID=$!
  trap 'kill "$STUDIO_SERVER_PID" 2>/dev/null' EXIT
  for STUDIO_RETRY in {1..30}; do
    /usr/bin/curl -fsS http://127.0.0.1:8765/api/health >/dev/null 2>&1 && break
    sleep 0.3
  done
  open http://127.0.0.1:8765
  wait "$STUDIO_SERVER_PID"
else
  open http://127.0.0.1:8765
fi
