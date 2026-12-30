"""DeskBuddy entry point and Qt/QML integration."""
from __future__ import annotations

import json
import logging
import os
import re
import site
import shutil
import signal
import sys
import sysconfig
from pathlib import Path

from PySide6.QtCore import ClassInfo, QObject, Property, QSocketNotifier, QTimer, Signal, Slot, QUrl
from PySide6.QtDBus import QDBusConnection
from PySide6.QtGui import QIcon, QImageReader
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuickControls2 import QQuickStyle
from PySide6.QtWidgets import QApplication, QMenu, QSystemTrayIcon

from .core.behavior import BehaviorEngine
from .animation.timing import frame_interval_ms
from .core.events import EventBus
from .core.settings import Settings
from .integrations.kwin import KWinBridge
from .pets.importer import export_pet, import_pet
from .pets.manager import PetManager

def _resource_root() -> Path:
    candidates = (
        Path(__file__).resolve().parent.parent,
        Path(sysconfig.get_path("data")) / "share" / "deskbuddy",
        Path(site.getuserbase()) / "share" / "deskbuddy",
    )
    return next((candidate for candidate in candidates if (candidate / "qml" / "Main.qml").is_file()), candidates[0])


ROOT = _resource_root()
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("deskbuddy")


@ClassInfo({"D-Bus Interface": "org.deskbuddy.DeskBuddy"})
class Controller(QObject):
    stateChanged = Signal()
    animationChanged = Signal()
    petChanged = Signal()
    visibleChanged = Signal()
    directionChanged = Signal()
    pausedChanged = Signal()
    settingsRequested = Signal()
    personalityChanged = Signal()
    displayModeChanged = Signal()

    def __init__(self) -> None:
        super().__init__()
        self.settings = Settings()
        self.manager = PetManager(ROOT / "pets")
        self.pets = self.manager.discover()
        selected_id = str(self.settings.get("active_pet_id", "byte"))
        self.index = next((i for i, (_, pet) in enumerate(self.pets) if pet.get("id") == selected_id), 0)
        self._state = "idle"
        self._behavior_state = "idle"
        self._visible = True
        self._paused = False
        self._debug = self.settings.boolean("debug", False)
        self._direction = 1
        self._frame = 0
        self._wake_signal = 0
        self._personality = {"energy": 72, "mood": 66, "curiosity": 48, "boredom": 24, "fatigue": 18}
        self._dimension_cache: dict[str, tuple[int, int]] = {}
        self.behavior = BehaviorEngine()
        self.events = EventBus(cooldown=1.0)
        self.events.subscribe(self.react)
        self.kw = KWinBridge()
        self.kw.event.connect(self.on_kwin_event)
        bus = QDBusConnection.sessionBus()
        if not bus.registerObject("/DeskBuddy", self, QDBusConnection.RegisterOption.ExportAllSlots):
            log.warning("Could not register DeskBuddy D-Bus object: %s", bus.lastError().message())
        if not bus.registerService("org.deskbuddy.DeskBuddy"):
            log.warning("Could not register DeskBuddy D-Bus service: %s", bus.lastError().message())
        self.kwin_available = self.kw.install_script()

        self.frame_timer = QTimer(self)
        self.frame_timer.timeout.connect(self.advance_frame)
        self._sync_frame_timer()
        self.behavior_timer = QTimer(self)
        self.behavior_timer.setSingleShot(True)
        self.behavior_timer.timeout.connect(self.autonomous_action)
        self.reaction_timer = QTimer(self)
        self.reaction_timer.setSingleShot(True)
        self.reaction_timer.timeout.connect(self.return_to_behavior)
        if not self.kwin_available:
            log.warning("KWin motion integration unavailable; autonomous desktop movement is disabled")
        if not self.kwin_available and self.settings.boolean("autonomy", True):
            self._schedule_behavior(1.0)

    @property
    def pet(self) -> dict:
        if self.pets:
            return self.pets[self.index][1]
        return {"id": "byte", "name": "Byte", "size": 96, "animations": {"idle": {"file": "sprites/idle.png", "frames": 1, "fps": 4}}}

    @property
    def reactions(self) -> dict:
        return self.pet.get("reactions", {})

    def _animation(self) -> dict:
        return self.pet.get("animations", {}).get(self._state) or self.pet.get("animations", {}).get("idle", {})

    def _get_state(self): return self._state
    def _get_visible(self): return self._visible
    def _get_paused(self): return self._paused
    def _get_name(self): return self.pet.get("name", "Byte")
    def _get_icon_source(self):
        folder = self.pets[self.index][0] if self.pets else ROOT / "pets" / "byte"
        icon = folder / self.pet.get("icon", "icon.png")
        if not icon.is_file(): icon = ROOT / "assets" / "icons" / "deskbuddy.png"
        return QUrl.fromLocalFile(str(icon)).toString()
    def _get_debug(self): return self._debug
    def _get_frame(self): return self._frame
    def _get_frames(self): return max(1, int(self._animation().get("frames", 1)))
    def _frame_dimensions(self):
        folder = self.pets[self.index][0] if self.pets else ROOT / "pets" / "byte"
        path = str(folder / self._animation().get("file", "sprites/idle.png"))
        if path in self._dimension_cache:
            return self._dimension_cache[path]
        reader = QImageReader(path)
        size = reader.size()
        count = self._get_frames()
        result = (max(1, size.width() // count), max(1, size.height())) if size.isValid() else (96, 96)
        self._dimension_cache[path] = result
        return result
    def _get_frame_width(self): return self._frame_dimensions()[0]
    def _get_frame_height(self): return self._frame_dimensions()[1]
    def _get_fps(self):
        fps = max(0.1, float(self._animation().get("fps", 6)))
        movement = self.pet.get("movement", {})
        if self._state in {"walk", "explore"}:
            reference = max(1, float(movement.get("walk_speed", 40)))
            fps *= self._get_walk_speed() / reference
        elif self._state == "run":
            reference = max(1, float(movement.get("run_speed", 90)))
            fps *= self._get_run_speed() / reference
        return max(0.1, min(30.0, fps))
    def _get_direction(self): return self._direction
    def _get_size(self): return int(self.settings.number("size", self.pet.get("size", 96)))
    def _get_walk_speed(self): return self.settings.number("walk_speed", self.pet.get("movement", {}).get("walk_speed", 40))
    def _get_run_speed(self): return self.settings.number("run_speed", self.pet.get("movement", {}).get("run_speed", 90))
    def _get_frequency(self): return self.settings.number("action_frequency", 1.0)
    def _get_allow_sleep(self): return self.settings.boolean("allow_sleep", True)
    def _get_autonomy(self): return self.settings.boolean("autonomy", True)
    def _get_window_reactions(self): return self.settings.boolean("window_reactions", True)
    def _get_mouse_reactions(self): return self.settings.boolean("mouse_reactions", True)
    def _get_wake_signal(self): return self._wake_signal
    def _get_display_mode(self): return self.settings.get("display_mode", "above")
    def _get_kwin_available(self): return self.kwin_available
    def _get_personality_summary(self):
        p = self._personality
        return f"E {p['energy']} · M {p['mood']} · C {p['curiosity']} · B {p['boredom']} · F {p['fatigue']}"

    def _get_source(self):
        folder = self.pets[self.index][0] if self.pets else ROOT / "pets" / "byte"
        return QUrl.fromLocalFile(str(folder / self._animation().get("file", "sprites/idle.png"))).toString()

    state = Property(str, _get_state, notify=stateChanged)
    visible = Property(bool, _get_visible, notify=visibleChanged)
    paused = Property(bool, _get_paused, notify=pausedChanged)
    name = Property(str, _get_name, notify=petChanged)
    iconSource = Property(str, _get_icon_source, notify=petChanged)
    debug = Property(bool, _get_debug, notify=petChanged)
    source = Property(str, _get_source, notify=animationChanged)
    frame = Property(int, _get_frame, notify=stateChanged)
    frames = Property(int, _get_frames, notify=stateChanged)
    frameWidth = Property(int, _get_frame_width, notify=stateChanged)
    frameHeight = Property(int, _get_frame_height, notify=stateChanged)
    fps = Property(float, _get_fps, notify=stateChanged)
    direction = Property(int, _get_direction, notify=directionChanged)
    size = Property(int, _get_size, notify=petChanged)
    walkSpeed = Property(float, _get_walk_speed, notify=petChanged)
    runSpeed = Property(float, _get_run_speed, notify=petChanged)
    frequency = Property(float, _get_frequency, notify=petChanged)
    allowSleep = Property(bool, _get_allow_sleep, notify=petChanged)
    autonomy = Property(bool, _get_autonomy, notify=petChanged)
    windowReactions = Property(bool, _get_window_reactions, notify=petChanged)
    mouseReactions = Property(bool, _get_mouse_reactions, notify=petChanged)
    wakeSignal = Property(int, _get_wake_signal, notify=petChanged)
    displayMode = Property(str, _get_display_mode, notify=displayModeChanged)
    kwinAvailable = Property(bool, _get_kwin_available, notify=displayModeChanged)
    personalitySummary = Property(str, _get_personality_summary, notify=personalityChanged)

    def _set_state(self, state: str) -> None:
        animations = self.pet.get("animations", {})
        resolved = state if state in animations else "idle"
        if resolved != self._state:
            self._state, self._frame = resolved, 0
            self.stateChanged.emit()
            self.animationChanged.emit()
            self._sync_frame_timer()

    def _sync_frame_timer(self) -> None:
        if not hasattr(self, "frame_timer"):
            return
        if self._visible and not self._paused and self._get_frames() > 1:
            self.frame_timer.start(max(33, frame_interval_ms(self._get_fps())))
        else:
            self.frame_timer.stop()

    def _schedule_behavior(self, seconds: float) -> None:
        if not self._paused:
            self.behavior_timer.start(max(500, round(seconds * 1000)))

    @Slot()
    def autonomous_action(self) -> None:
        if self._paused or not self._visible or not self.settings.boolean("autonomy", True):
            self._schedule_behavior(3)
            return
        action = self.behavior.next_action(self.settings.boolean("allow_sleep", True), self.frequency)
        if not self.kwin_available:
            # Never render an apparent walk/run when no compositor can move the window.
            self._set_state(action.state.value if action.movement == "none" else "idle")
            self._personality = {key: round(getattr(self.behavior.personality, key)) for key in self._personality}
            self.personalityChanged.emit()
        self._schedule_behavior(action.duration + self.behavior.next_delay(self.frequency))

    @Slot()
    def advance_frame(self) -> None:
        if not self._visible or self._paused or self.frames <= 1:
            return
        self._frame += 1
        if self._frame >= self.frames:
            if self._animation().get("loop", True):
                self._frame = 0
            else:
                self._frame = self.frames - 1
                self.frame_timer.stop()
        self.stateChanged.emit()

    @Slot(str)
    def react(self, event: str, animation: str) -> None:
        if event == "pet_clicked" and self._behavior_state == "sleep":
            self._behavior_state = "idle"
        self._set_state(animation)
        animation = self.pet.get("animations", {}).get(self._state, {})
        if not animation.get("loop", True) or self._state in {"curious", "dragged"}:
            fps = max(0.1, float(animation.get("fps", 6)))
            frames = max(1, int(animation.get("frames", 1)))
            self.reaction_timer.start(max(300, round(frames * 1000 / fps)))

    @Slot()
    def return_to_behavior(self) -> None:
        if not self._paused:
            self._set_state(self._behavior_state)

    @Slot(str)
    def on_kwin_event(self, name: str) -> None:
        log.info("KWin event: %s", name)
        if name.startswith("behavior_"):
            self._behavior_state = name.removeprefix("behavior_")
            self.reaction_timer.stop()
            self._set_state(self._behavior_state)
            return
        if name.startswith("needs:"):
            try:
                values = [int(value) for value in name.partition(":")[2].split(",")]
                self._personality = dict(zip(("energy", "mood", "curiosity", "boredom", "fatigue"), values))
                self.personalityChanged.emit()
            except (TypeError, ValueError):
                log.warning("Invalid KWin personality update: %s", name)
            return
        if name == "direction_left":
            self._direction = -1
            self.directionChanged.emit()
            return
        if name == "direction_right":
            self._direction = 1
            self.directionChanged.emit()
            return
        fallbacks = {
            "window_opened": "surprised", "window_closed": "happy",
            "active_window_changed": "curious", "window_minimized": "curious",
            "window_fullscreen": "surprised", "terminal_opened": "coding",
            "browser_opened": "curious",
        }
        if name in fallbacks and self.settings.boolean("window_reactions", True):
            self.events.publish(name, self.reactions.get(name, fallbacks[name]), 4)
            self.events.dispatch_next()

    @Slot()
    def toggle(self) -> None:
        self._visible = not self._visible
        self.visibleChanged.emit()
        self._sync_frame_timer()
        if not self.kwin_available:
            if self._visible and not self._paused and self.settings.boolean("autonomy", True):
                self._schedule_behavior(0.5)
            else:
                self.behavior_timer.stop()

    @Slot()
    def togglePause(self) -> None:
        self._paused = not self._paused
        self.pausedChanged.emit()
        self._sync_frame_timer()
        if self._paused:
            self.behavior_timer.stop()
        elif not self.kwin_available and self._visible and self.settings.boolean("autonomy", True):
            self._schedule_behavior(0.5)

    @Slot()
    def nextPet(self) -> None:
        if self.pets:
            self.index = (self.index + 1) % len(self.pets)
            self.settings.set("active_pet_id", self.pet.get("id", "byte"))
            self._set_state("idle")
            self.petChanged.emit()
            self.stateChanged.emit()
            self.animationChanged.emit()

    @Slot()
    def petClicked(self) -> None:
        self._wake_signal += 1
        self.petChanged.emit()
        animation = "happy" if self._state != "sleep" else "happy"
        self.events.publish("pet_clicked", self.reactions.get("pet_clicked", animation), 8)
        self.events.dispatch_next()

    @Slot()
    def hoverPet(self) -> None:
        if self.settings.boolean("mouse_reactions", True) and self._state not in {"sleep", "happy", "surprised"}:
            self.events.publish("hover", self.reactions.get("hover", "curious"), 2)
            self.events.dispatch_next()

    @Slot()
    def petDragged(self) -> None:
        self.events.publish("dragged", "dragged", 5)
        self.events.dispatch_next()

    @Slot(str, "QVariant")
    def updateSetting(self, key: str, value) -> None:
        key = key.removeprefix("behavior/")
        self.settings.set(key, value)
        if key == "debug":
            self._debug = bool(value)
        self.petChanged.emit()
        if key in {"walk_speed", "run_speed"}:
            self._sync_frame_timer()
        if key == "autonomy" and not self.kwin_available:
            if bool(value) and self._visible and not self._paused:
                self._schedule_behavior(0.5)
            else:
                self.behavior_timer.stop()
        if key == "action_frequency" and not self._paused and self._visible and not self.kwin_available:
            self._schedule_behavior(0.5)

    @Slot(str)
    def setDisplayMode(self, mode: str) -> None:
        if mode not in {"normal", "above", "desktop"}:
            return
        self.settings.set("display_mode", mode)
        self.displayModeChanged.emit()

    @Slot(str)
    def importPackage(self, path: str) -> None:
        try:
            import_pet(Path(QUrl(path).toLocalFile() or path), self.manager.user_root)
            self.pets = self.manager.discover()
            self.petChanged.emit()
            self.stateChanged.emit()
            self.animationChanged.emit()
        except Exception as exc:
            log.exception("Pet import failed: %s", exc)

    @Slot(str)
    def exportPackage(self, path: str) -> None:
        if self.pets:
            target = Path(QUrl(path).toLocalFile() or path)
            if target.suffix != ".deskpet":
                target = target.with_suffix(".deskpet")
            export_pet(self.pets[self.index][0], target)

    @Slot(str, str)
    def createPet(self, name: str, author: str) -> None:
        safe_id = re.sub(r"[^a-z0-9_-]+", "-", name.lower()).strip("-") or "new-pet"
        target = self.manager.user_root / safe_id
        if target.exists():
            return
        shutil.copytree(ROOT / "pets" / "byte", target)
        data = json.loads((target / "pet.json").read_text(encoding="utf-8"))
        data.update(id=safe_id, name=name.strip() or "My Pet", author=author.strip() or "You")
        (target / "pet.json").write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        self.pets = self.manager.discover()
        self.index = next((i for i, (_, pet) in enumerate(self.pets) if pet["id"] == safe_id), 0)
        self.settings.set("active_pet_id", self.pet.get("id", "byte"))
        self._set_state("idle")
        self.petChanged.emit()
        self.stateChanged.emit()
        self.animationChanged.emit()

    @Slot(str, name="notifyEvent")
    def notify_event(self, name: str) -> None:
        self.on_kwin_event(name)

    @Slot()
    def shutdown(self) -> None:
        self.kw.stop_script()


def main() -> int:
    # Avoid loading KDE's org.kde.desktop plugin from a system Qt tree that may
    # not match the Qt libraries bundled by PySide6.
    QQuickStyle.setStyle("Basic")
    app = QApplication(sys.argv)
    app.setApplicationName("DeskBuddy")
    app.setDesktopFileName("deskbuddy")
    app.setQuitOnLastWindowClosed(False)

    # Wake Qt's event loop from POSIX termination signals. Writing a byte from
    # the handler is async-signal-safe; actual Qt shutdown stays in the GUI loop.
    signal_read, signal_write = os.pipe()
    os.set_blocking(signal_read, False)
    os.set_blocking(signal_write, False)

    # CPython writes the signal number straight to this pipe in its low-level
    # handler, so Qt wakes even while its C++ event loop is waiting.
    signal.set_wakeup_fd(signal_write, warn_on_full_buffer=False)
    signal.signal(signal.SIGINT, lambda *_args: None)
    signal.signal(signal.SIGTERM, lambda *_args: None)
    signal_notifier = QSocketNotifier(signal_read, QSocketNotifier.Type.Read, app)

    def stop_from_signal(*_args):
        try:
            os.read(signal_read, 64)
        except OSError:
            pass
        app.quit()

    signal_notifier.activated.connect(stop_from_signal)
    controller = Controller()
    engine = QQmlApplicationEngine()
    engine.rootContext().setContextProperty("buddy", controller)
    engine.load(QUrl.fromLocalFile(str(ROOT / "qml" / "Main.qml")))
    if not engine.rootObjects():
        return 1
    tray = QSystemTrayIcon()

    def refresh_tray():
        tray.setToolTip("DeskBuddy — " + controller.name)
        icon_path = QUrl(controller.iconSource).toLocalFile()
        if icon_path:
            tray.setIcon(QIcon(icon_path))

    refresh_tray()
    controller.petChanged.connect(refresh_tray)
    menu = QMenu()
    menu.addAction("Показать / скрыть").triggered.connect(controller.toggle)
    menu.addAction("Пауза / продолжить").triggered.connect(controller.togglePause)
    menu.addAction("Следующий питомец").triggered.connect(controller.nextPet)
    menu.addAction("Открыть настройки").triggered.connect(controller.settingsRequested.emit)
    menu.addAction("Завершить").triggered.connect(app.quit)
    tray.setContextMenu(menu)
    if QSystemTrayIcon.isSystemTrayAvailable():
        tray.show()
    app.aboutToQuit.connect(controller.shutdown)
    def close_signal_pipe():
        signal.set_wakeup_fd(-1)
        os.close(signal_read)
        os.close(signal_write)

    app.aboutToQuit.connect(close_signal_pipe)
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
