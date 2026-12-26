#!/usr/bin/env bash
set -euo pipefail

# Viral Shorts Studio — Reproducible Linux Setup Script
# Installs FFmpeg + OFL fonts, Python 3.12 venv with google-genai/rembg/cv2/yt-dlp,
# verifies HyperFrames CLI, and downloads offline JS libraries for deterministic renders.

PLUGIN_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VENV_DIR="${VSS_VENV_DIR:-$HOME/.local/share/viral-shorts-studio/venv}"
VENDOR_DIR="$PLUGIN_ROOT/references/templates/hyperframes-9x16/vendor"

echo "[setup_env] Plugin root: $PLUGIN_ROOT"
echo "[setup_env] Venv target: $VENV_DIR"

# 1. System packages (Debian/Ubuntu)
if command -v apt-get >/dev/null 2>&1; then
  NEED_APT=0
  command -v ffmpeg >/dev/null 2>&1 || NEED_APT=1
  [ -f /usr/share/fonts/opentype/inter/InterDisplay-Bold.otf ] || NEED_APT=1
  if [ "$NEED_APT" -eq 1 ]; then
    echo "[setup_env] Installing ffmpeg + OFL fonts..."
    sudo apt-get update -qq
    sudo apt-get install -y -qq ffmpeg fonts-inter fonts-dejavu-core fonts-liberation fonts-noto-core fontconfig libgl1 libglib2.0-0
  else
    echo "[setup_env] ffmpeg + OFL fonts already installed: $(ffmpeg -version | head -1)"
  fi
fi

# 2. Node + HyperFrames
if ! command -v node >/dev/null 2>&1; then
  echo "[setup_env] ERROR: Node.js 18+ is required for HyperFrames." >&2
  exit 1
fi
echo "[setup_env] Node: $(node --version)"
HYPERFRAMES_NO_TELEMETRY=1 npx -y hyperframes --version

# 3. Python virtualenv (uv preferred, python3 -m venv fallback)
mkdir -p "$(dirname "$VENV_DIR")"
if command -v uv >/dev/null 2>&1; then
  uv venv "$VENV_DIR" --python 3.12 || uv venv "$VENV_DIR"
  uv pip install --python "$VENV_DIR/bin/python" -U \
    "google-genai>=3.8.0" pillow numpy scipy opencv-python-headless \
    onnxruntime "rembg[cpu]" yt-dlp jsonschema requests pydantic
else
  python3 -m venv "$VENV_DIR"
  "$VENV_DIR/bin/pip" install -U pip \
    "google-genai>=3.8.0" pillow numpy scipy opencv-python-headless \
    onnxruntime "rembg[cpu]" yt-dlp jsonschema requests pydantic
fi

# 4. Offline JS vendor libraries (no CDN dependency during HyperFrames render)
mkdir -p "$VENDOR_DIR"
download_if_missing() {
  local url="$1"
  local dst="$2"
  if [ ! -f "$dst" ]; then
    echo "[setup_env] Fetching $(basename "$dst")..."
    curl -fsSL "$url" -o "$dst"
  fi
}

download_if_missing "https://cdn.jsdelivr.net/npm/gsap@3.12.7/dist/gsap.min.js" "$VENDOR_DIR/gsap.min.js"
download_if_missing "https://cdn.jsdelivr.net/npm/three@0.160.0/build/three.min.js" "$VENDOR_DIR/three.min.js"
download_if_missing "https://cdn.jsdelivr.net/npm/d3@7.9.0/dist/d3.min.js" "$VENDOR_DIR/d3.min.js"
download_if_missing "https://cdn.jsdelivr.net/npm/topojson-client@3.1.0/dist/topojson-client.min.js" "$VENDOR_DIR/topojson-client.min.js"
download_if_missing "https://cdn.jsdelivr.net/npm/roughjs@4.6.6/bundled/rough.js" "$VENDOR_DIR/rough.js"

echo "[setup_env] Done! Activate Python with: source $VENV_DIR/bin/activate"
