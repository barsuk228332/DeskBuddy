# DeskBuddy 0.3.0

**Your desktop. Your little friend.** A Linux desktop pet built with Python, PySide6, Qt Quick and an optional KDE KWin 6 script. Byte is the bundled original pixel badger.

## Personality update

- A lightweight Utility AI tracks energy, mood, curiosity, boredom and fatigue. Scores, action priorities and per-action cooldowns shape wandering, running, sitting, resting, sleeping and exploring. Need values appear only in debug mode.
- KWin continues to own window placement on Wayland. The pet chooses work-area targets across connected outputs and moves smoothly; walk/run speed affects both movement and the selected sprite animation. Autonomy can be disabled in settings.
- Three stacking modes are available in settings and the pet's right-click menu: normal, always above (`keepAbove`) and desktop-only (`keepBelow`). KWin applies these modes without keyboard focus. Their exact appearance depends on the compositor and must be checked on the target Plasma release.
- Ctrl+C, SIGINT and SIGTERM wake the Qt event loop through a signal pipe and close the app cleanly.
- Sprite-sheet playback, per-animation FPS, nearest-neighbor rendering and `.deskpet` packages remain supported. Missing optional states fall back to idle.

Byte's default artwork has since been replaced by the supplied Byte Deluxe package. Its ten original 1024×256 sheets and 256×256 icon are included unchanged; the built-in id remains `byte`. Per-animation FPS, including fractional rates such as 1.5 FPS for sleep, is retained. The selected pet id and its tray icon are restored across launches. `rest` uses the `sit` sheet and `explore` uses the `walk` sheet.

## Arch Linux / CachyOS install

```bash
sudo pacman -S --needed python pyside6 python-psutil qt6-declarative qt6-wayland
git clone https://github.com/barsuk228332/DeskBuddy.git
cd DeskBuddy
python -m venv --system-site-packages .venv
. .venv/bin/activate
pip install .
deskbuddy
```

The wheel installs QML, Byte's pet files and the KWin script into application data. No `QML_IMPORT_PATH` override is required. `scripts/install.sh` installs the app and XDG autostart entry; `scripts/uninstall.sh` removes the app and launcher but keeps pets/settings.

## KDE Plasma 6 Wayland diagnostics

Launch `deskbuddy` from a terminal and check for `KWin script loaded` in the log. On a working KWin session the pet should wander within panel-aware work areas, pause while the pointer is over it, and resume after the pointer leaves. Right-click for settings, pause and stacking mode. Toggle Debug to display state and needs.

If the log says KWin integration unavailable, confirm the session bus can reach `org.kde.KWin` and KWin scripting is available. The app talks to KWin directly over D-Bus; `qdbus6` is optional for manual inspection. The app reports movement unavailable instead of relying on client-side Wayland positioning. Validate walking across outputs, panel bounds, `keepAbove`/`keepBelow`, pointer drag, window events, fullscreen behavior and autostart manually on CachyOS KDE Plasma 6 Wayland. Wayland compositors may interpret stacking and desktop-only modes differently. Walking along window borders is not implemented.

## Pet format

See [docs/PET_FORMAT.md](docs/PET_FORMAT.md). A package is data-only JSON and PNG. `idle` is required; any other state is optional and falls back to idle. Sprite sheets are horizontal strips. Existing schema version 1 packages continue to load.

## Development checks

```bash
python -m compileall -q deskbuddy main.py
python -m pytest -q
```

An offscreen environment can validate Python, tests and QML loading but cannot verify KWin-controlled geometry or stacking. There is no runtime network access or telemetry. License: MIT.
