#!/usr/bin/env bash
set -euo pipefail
python -m pip uninstall -y deskbuddy
rm -f "${XDG_DATA_HOME:-$HOME/.local/share}/applications/deskbuddy.desktop" "${XDG_CONFIG_HOME:-$HOME/.config}/autostart/deskbuddy.desktop"
echo 'Pet data and settings were kept in XDG directories.'
