# DeskBuddy 0.2.0

**Your desktop. Your little friend.** A Linux desktop pet built with Python, PySide6, Qt Quick and an optional KDE KWin 6 script. Byte is the bundled original pixel badger.

## What's new in 0.2.0

- Byte chooses weighted idle, walk, run, sit, sleep and curious actions with varied durations. KWin moves the actual top-level pet window through its scripting API, using the panel-aware placement area and a smooth 16 ms movement tick. Movement runs only when KWin integration loads successfully.
- Reactions cover window open/close, active application, minimize/fullscreen, terminal/browser launch, mouse hover/click and drag. KWin sends coarse events only; window titles, contents and input are not collected.
- Sprite sheets now play frame-by-frame with per-animation FPS/loop settings and nearest-neighbor rendering. Temporary frames exist for idle, walk, run, sit, sleep, happy, surprised, curious, dragged and coding.
- Debug text is hidden by default. Right-click opens settings/pause/hide/quit. Behavior controls persist through Qt settings and apply immediately. `.deskpet` support remains compatible; missing state art falls back to idle.
- Qt Quick Controls uses its built-in Basic style, avoiding a required `org.kde.desktop` import and mismatched system Qt style plugins.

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

The wheel installs QML, Byte's pet files and the KWin script into the application data directory. No `QML_IMPORT_PATH` override is required. `scripts/install.sh` installs the app and XDG autostart entry; `scripts/uninstall.sh` removes the app and launcher but keeps pets/settings.

## KDE Plasma 6 Wayland diagnostics

Launch `deskbuddy` from a terminal and check for `KWin script loaded` in the log. On a working KWin session the pet should wander within panel-aware monitor work areas, pause while the pointer is over it, and resume after the pointer leaves. Right-click the pet for settings. Toggle Debug to display state text.

If the log says KWin integration unavailable, confirm the session bus can reach `org.kde.KWin` and that KWin scripting is available. The app calls KWin directly over D-Bus; `qdbus6` is optional for manual inspection. The app deliberately reports movement unavailable instead of pretending QWindow positioning works. Validate `windowAdded`, minimize/fullscreen signals, multi-monitor work areas, pointer drag and autostart manually on CachyOS KDE Plasma 6 Wayland. KWin API behavior can vary between Plasma releases.

## Pet format

See [docs/PET_FORMAT.md](docs/PET_FORMAT.md). A package is data-only JSON and PNG. `idle` is required; any other state is optional and falls back to idle. Sprite sheets are horizontal strips. Existing schema version 1 packages continue to load.

## Development checks

```bash
python -m compileall -q deskbuddy main.py
python -m pytest -q
```

The offscreen environment can validate Python, tests and QML loading but cannot verify KWin-controlled geometry. There is no runtime network access or telemetry. License: MIT.
