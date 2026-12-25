#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
DATA="${XDG_DATA_HOME:-$HOME/.local/share}/orbit-pet"
CONFIG="${XDG_CONFIG_HOME:-$HOME/.config}"
BIN="$HOME/.local/bin"
VOICE=0
AUTOSTART=0
for arg in "$@"; do
  case "$arg" in
    --voice) VOICE=1 ;;
    --autostart) AUTOSTART=1 ;;
    --help|-h) echo "Usage: scripts/install.sh [--voice] [--autostart]"; exit 0 ;;
    *) echo "Unknown option: $arg" >&2; exit 2 ;;
  esac
done
if [[ "$(id -u)" == 0 ]]; then
  echo "Run as your regular desktop user, not with sudo." >&2; exit 1
fi
if ! command -v python3 >/dev/null; then
  echo "Install Python 3 and its venv module first: sudo apt install python3 python3-venv" >&2; exit 1
fi
python3 -c 'import sys; assert sys.version_info >= (3,10), "Python 3.10+ required"'
mkdir -p "$DATA/app" "$BIN" "${XDG_DATA_HOME:-$HOME/.local/share}/applications"
if ! python3 -m venv "$DATA/app/venv"; then
  echo "Install venv support: sudo apt install python3-venv" >&2; exit 1
fi
VENV="$DATA/app/venv"
if [[ "$VOICE" == 1 ]]; then
  "$VENV/bin/python" -m pip install "$ROOT[voice]"
else
  "$VENV/bin/python" -m pip install "$ROOT"
fi
cp "$ROOT/assets/orbit-icon.png" "$DATA/app/orbit-icon.png"
"$VENV/bin/python" - "$BIN" "$DATA" "$CONFIG" "$AUTOSTART" <<'PY'
import os, shlex, sys
from pathlib import Path
bin_dir, data, config = map(Path, sys.argv[1:4])
launcher = bin_dir / "orbit-pet"
# Refuse to overwrite unrelated launchers.
marker = "# Orbit desktop pet launcher"
if launcher.exists() and marker not in launcher.read_text(errors="replace"):
    raise SystemExit(f"Refusing to overwrite existing launcher: {launcher}")
launcher.write_text(
    "#!/usr/bin/env bash\n" + marker + "\nexec " +
    shlex.quote(str(data / "app/venv/bin/python")) + ' -m orbit_pet "$@"\n'
)
launcher.chmod(0o755)
def exec_quote(s):
    # Freedesktop Exec argument quoting; percent is a field-code escape.
    s = str(s).replace("%", "%%")
    for char in ["\\", '"', "$", "`"]:
        s = s.replace(char, "\\" + char)
    return '"' + s + '"'
def desktop_value(s):
    return str(s).replace("\\", "\\\\").replace("\n", "\\n")
desktop = "[Desktop Entry]\nType=Application\nName=Orbit AI Pet\nComment=Local AI desktop companion\n"
desktop += "Exec=" + desktop_value(exec_quote(launcher)) + "\n"
desktop += "Icon=" + desktop_value(data / "app/orbit-icon.png") + "\n"
desktop += "Terminal=false\nCategories=Utility;\nStartupNotify=false\n"
target = data.parent / "applications/org.orbitpet.Orbit.desktop"
def write_desktop(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(desktop)
write_desktop(target)
if sys.argv[4] == "1":
    write_desktop(config / "autostart/org.orbitpet.Orbit.desktop")
PY
echo
echo "Installed Orbit! Run: $BIN/orbit-pet --chat"
echo "Use Settings → Find installed models to select your Ollama model."
if [[ "$VOICE" == 1 ]]; then
  echo "For microphone setup, follow the README to download a Whisper model explicitly."
fi
