#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ "$(uname -s)" != Darwin || "$(uname -m)" != arm64 ]]; then
  echo "This setup requires an Apple Silicon Mac running a native arm64 terminal." >&2
  exit 1
fi
STUDIO_PYTHON="${STUDIO_PYTHON:-python3.12}"
if [[ ! -x .venv/bin/python ]]; then
  if ! command -v "$STUDIO_PYTHON" >/dev/null 2>&1; then
    echo "Install Python 3.12 first: brew install python@3.12" >&2
    exit 1
  fi
  "$STUDIO_PYTHON" -m venv .venv
fi
.venv/bin/python -c 'import sys; assert sys.version_info[:2] == (3, 12), "Use a Python 3.12 virtual environment"'
if command -v uv >/dev/null 2>&1; then
  uv pip install --python .venv/bin/python -r requirements-dev.txt
else
  .venv/bin/python -m ensurepip --upgrade
  .venv/bin/python -m pip install -r requirements-dev.txt
fi

# Keep an existing runtime. Fresh installs use a fixed, checksummed release.
if [[ ! -x tools/nemo/bin/nemo-speech ]]; then
  STUDIO_NEMO_ARCHIVE="nemo-speech-0.2.0-macos-aarch64-metal.tar.gz"
  STUDIO_DOWNLOAD_DIR="$(mktemp -d)"
  trap 'rm -rf "$STUDIO_DOWNLOAD_DIR"' EXIT
  curl -fL --retry 3 \
    "https://github.com/NVIDIA/NeMo-Speech.cpp/releases/download/v0.2.0/$STUDIO_NEMO_ARCHIVE" \
    -o "$STUDIO_DOWNLOAD_DIR/$STUDIO_NEMO_ARCHIVE"
  echo "5cb02ba7c04f0b5585ce5cde9c830be5f0b7dfb4c83083c500109c381b4f2da9  $STUDIO_DOWNLOAD_DIR/$STUDIO_NEMO_ARCHIVE" | shasum -a 256 -c -
  mkdir -p tools/nemo
  tar -xzf "$STUDIO_DOWNLOAD_DIR/$STUDIO_NEMO_ARCHIVE" -C tools/nemo --strip-components=1
fi
.venv/bin/python scripts/setup_models.py
echo "Setup complete. Run pnpm dev, then open http://127.0.0.1:8765"
