#!/usr/bin/env bash
set -euo pipefail
DATA="${XDG_DATA_HOME:-$HOME/.local/share}/orbit-pet"
CONFIG="${XDG_CONFIG_HOME:-$HOME/.config}"
LAUNCHER="$HOME/.local/bin/orbit-pet"
if [[ "$(id -u)" == 0 ]]; then echo "Run as the desktop user." >&2; exit 1; fi
if [[ -f "$LAUNCHER" ]] && grep -Fq '# Orbit desktop pet launcher' "$LAUNCHER"; then
  rm -- "$LAUNCHER"
fi
rm -f -- "${XDG_DATA_HOME:-$HOME/.local/share}/applications/org.orbitpet.Orbit.desktop" "$CONFIG/autostart/org.orbitpet.Orbit.desktop"
rm -rf -- "$DATA/app"
echo "Orbit application files removed. Your settings and memory were preserved:"
echo "$DATA/memory.sqlite3"
echo "$CONFIG/orbit-pet/settings.json"
