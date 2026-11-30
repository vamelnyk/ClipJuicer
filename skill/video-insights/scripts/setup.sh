#!/usr/bin/env bash
# One-time setup for the video-insights skill. Safe to re-run.
# Installs only the light dependencies: labeling is done by the host AI, so
# neither the Anthropic SDK nor Whisper is needed.
set -uo pipefail
PY="${PYTHON:-python3}"

if ! "$PY" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)' 2>/dev/null; then
  echo "ERROR: Python 3.10+ is required (found: $("$PY" --version 2>&1))." >&2
  exit 1
fi

missing=$("$PY" - <<'EOF'
import importlib.util as u
mods = {"click": "click", "pydantic": "pydantic", "yaml": "pyyaml", "rich": "rich", "PIL": "pillow"}
print(" ".join(pkg for mod, pkg in mods.items() if u.find_spec(mod) is None))
EOF
)
if [ -n "$missing" ]; then
  echo "Installing: $missing"
  "$PY" -m pip install --quiet $missing 2>/dev/null \
    || "$PY" -m pip install --quiet --user $missing 2>/dev/null \
    || "$PY" -m pip install --quiet --break-system-packages $missing \
    || { echo "ERROR: pip install failed. Install manually: $missing" >&2; exit 1; }
fi
echo "Python dependencies: OK"

if command -v ffmpeg >/dev/null 2>&1 && command -v ffprobe >/dev/null 2>&1; then
  echo "ffmpeg: OK ($(ffmpeg -version | head -n1 | cut -d' ' -f1-3))"
else
  echo "ffmpeg: NOT FOUND. Transcript analysis works; rendering clips does not."
  echo "  macOS: brew install ffmpeg | Debian/Ubuntu: apt-get install ffmpeg | Windows: winget install ffmpeg"
fi

if "$PY" -c 'import faster_whisper' 2>/dev/null; then
  echo "Whisper: available (recordings without a transcript can be transcribed)"
else
  echo "Whisper: not installed (only needed for recordings without a transcript: pip install faster-whisper)"
fi
