#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
python -m pip install --user .
mkdir -p "${XDG_DATA_HOME:-$HOME/.local/share}/applications" "${XDG_CONFIG_HOME:-$HOME/.config}/autostart"
install -Dm644 packaging/deskbuddy.desktop "${XDG_DATA_HOME:-$HOME/.local/share}/applications/deskbuddy.desktop"
install -Dm644 packaging/deskbuddy.desktop "${XDG_CONFIG_HOME:-$HOME/.config}/autostart/deskbuddy.desktop"
