#!/usr/bin/env bash
# Run from a dedicated active Conda environment. No sudo or global Conda changes.
set -euo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
VOICE=0
AUTOSTART=0
XCB=0
for arg in "$@"; do
  case "$arg" in
    --voice) VOICE=1 ;;
    --autostart) AUTOSTART=1 ;;
    --xcb) XCB=1 ;;
    --help|-h) echo "Usage: scripts/install-conda.sh [--voice] [--autostart] [--xcb]"; exit 0 ;;
    *) echo "Unknown option: $arg" >&2; exit 2 ;;
  esac
done
if [[ "$(id -u)" == 0 ]]; then echo "Run as your regular desktop user." >&2; exit 1; fi
if [[ -z "${CONDA_PREFIX:-}" || "${CONDA_DEFAULT_ENV:-}" == "base" || ! -x "$CONDA_PREFIX/bin/python" ]]; then
  echo "Activate a dedicated Conda environment first: conda activate orbit-pet" >&2; exit 1
fi
PYTHON="$CONDA_PREFIX/bin/python"
"$PYTHON" -c 'import sys; assert sys.version_info >= (3,10), "Python 3.10+ required"'
if [[ "$VOICE" == 1 ]]; then
  "$PYTHON" -m pip install "$ROOT[voice]"
else
  "$PYTHON" -m pip install "$ROOT"
fi
"$PYTHON" - "$ROOT" "$AUTOSTART" "$XCB" <<'PY'
import os
from pathlib import Path
import shutil
import sys
root = Path(sys.argv[1])
data = Path(os.environ.get("XDG_DATA_HOME", Path.home()/".local/share"))
config = Path(os.environ.get("XDG_CONFIG_HOME", Path.home()/".config"))
target = data/"applications"/"org.orbitpet.Orbit-conda.desktop"
autostart = config/"autostart"/"orbit-pet.desktop"
legacy = config/"autostart"/"org.orbitpet.Orbit.desktop"
marker = "Name=Orbit AI Pet"
def check(path):
    if path.exists() and marker not in path.read_text(errors="replace"):
        raise SystemExit(f"Refusing to overwrite an unrelated file: {path}")
check(target)
if sys.argv[2] == "1":
    check(autostart)
    if legacy.exists():
        raise SystemExit(f"An older venv autostart entry exists: {legacy}. Disable it first to avoid duplicate launches.")
icon = data/"orbit-pet"/"orbit-icon.png"
icon.parent.mkdir(parents=True, exist_ok=True)
shutil.copyfile(root/"assets"/"orbit-icon.png", icon)
def quote(value):
    s = str(value).replace("%", "%%")
    for char in ["\\", '"', "$", "`"]:
        s = s.replace(char, "\\"+char)
    return '"'+s+'"'
def escape(value):
    return str(value).replace("\\", "\\\\").replace("\n", "\\n")
args = [sys.executable, "-m", "orbit_pet"]
if sys.argv[3] == "1":
    args = ["env","QT_QPA_PLATFORM=xcb"]+args
entry = "[Desktop Entry]\nType=Application\nName=Orbit AI Pet\nComment=Local AI Desktop Companion\n"
entry += "Exec="+escape(" ".join(quote(a) for a in args))+"\nIcon="+escape(icon)+"\n"
entry += "Terminal=false\nCategories=Utility;\nStartupNotify=false\nX-GNOME-Autostart-enabled=true\n"
for path in [target]+([autostart] if sys.argv[2] == "1" else []):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(entry)
    print("Created:",path)
PY
echo "Orbit installed in $CONDA_PREFIX"
if [[ "$XCB" == 1 ]]; then
  echo "Launch: QT_QPA_PLATFORM=xcb python -m orbit_pet"
else
  echo "Launch: python -m orbit_pet"
fi
