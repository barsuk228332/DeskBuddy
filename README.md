# DeskBuddy

**Your desktop. Your little friend.** A small, extensible virtual pet for Linux, built with Python, PySide6 and Qt Quick. Byte is the bundled original pixel badger.

## Current features

- Transparent, frameless, non-focusable Qt Quick pet overlay with pixel-crisp image rendering, click reaction and drag movement.
- Packaged data-only pets, schema validation, sprite sheet metadata, animation FPS/loop settings and reaction mapping.
- Safe `.deskpet` ZIP import/export (path traversal blocked; 25 MiB and 256-file caps; JSON/PNG only).
- XDG user pet storage, persistent Qt settings, system tray controls, starter-pet creation, Russian UI and English-ready architecture.
- Priority event queue with cooldown; low-rate resource monitor module; optional KWin coarse window-event script.

## Install on Arch Linux / CachyOS

```bash
sudo pacman -S --needed python python-pyside6 python-psutil qt6-declarative qt6-wayland
git clone https://github.com/barsuk228332/DeskBuddy.git
cd DeskBuddy
python -m venv --system-site-packages .venv
. .venv/bin/activate
pip install -e .
deskbuddy
```

The system packages should be preferred on Arch so Python bindings match Qt. `python -m deskbuddy.app` can also be used from the checkout. For development, `pip install -e '.[dev]'` is not currently needed.

## Wayland / KDE Plasma 6

The overlay uses Qt's frameless, always-on-top, tool and no-focus flags. Actual stacking, work-area behavior, pointer transparency and multi-monitor placement remain compositor-controlled. Wayland intentionally prevents arbitrary clients from inspecting other windows or positioning themselves relative to them. KWin's scripting interface is optional and version/configuration dependent; if `qdbus6` is unavailable, the app continues without window events. The included script uses coarse window lifecycle events only and does not collect titles, contents or input.

Plasma/KWin behavior, tray support, multi-monitor/DPI placement, fullscreen hiding, and input transparency need manual validation on a real CachyOS KDE Plasma 6 Wayland session. Click-through is not enabled because Qt/Wayland support is compositor-specific and could make the pet inaccessible.

## Pet format

See [docs/PET_FORMAT.md](docs/PET_FORMAT.md). A pet is a directory containing `pet.json`, an optional `icon.png`, and referenced PNG assets. Only `idle` is mandatory. Each animation has `file`, `frames`, `fps`, and `loop`; for sprite sheets frames are laid out horizontally. Missing optional reactions fall back to idle. Users can create a starter pet from the settings window; import/export is available there too.

## Development

```bash
python -m compileall -q deskbuddy
python -m pytest
```

The full UI requires a Qt 6 desktop session. No telemetry or network access is used at runtime. License: MIT.
