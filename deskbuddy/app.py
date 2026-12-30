"""DeskBuddy entry point and Qt/QML integration."""
from __future__ import annotations
import json
import logging
import random
import sys
from pathlib import Path
from PySide6.QtCore import QObject, Property, QTimer, Signal, Slot, QUrl
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtWidgets import QApplication, QSystemTrayIcon, QMenu
from PySide6.QtDBus import QDBusConnection, QDBusMessage
from .core.events import EventBus
from .core.settings import Settings
from .pets.manager import PetManager
from .integrations.kwin import KWinBridge

ROOT = Path(__file__).resolve().parent.parent
logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
log = logging.getLogger("deskbuddy")


class Controller(QObject):
    stateChanged = Signal()
    petChanged = Signal()
    visibleChanged = Signal()
    def __init__(self) -> None:
        super().__init__()
        self.settings = Settings()
        self.manager = PetManager(ROOT / "pets")
        self.pets = self.manager.discover()
        self.index = 0
        self._state = "idle"
        self._visible = True
        self.events = EventBus()
        self.events.subscribe(self.react)
        self.events.publish("startup", "idle", 1)
        self.events.dispatch_next()
        self.kw = KWinBridge()
        self.kw.event.connect(lambda name: self.events.publish(name, self.reactions.get(name, "idle"), 4))
        QDBusConnection.sessionBus().registerObject("/DeskBuddy", self, QDBusConnection.RegisterOption.ExportAllSlots)
        QDBusConnection.sessionBus().registerService("org.deskbuddy.DeskBuddy")
        self.kw.install_script()
        self.timer = QTimer(self)
        self.timer.setInterval(5000)
        self.timer.timeout.connect(self.random_action)
        self.timer.start()

    @property
    def pet(self) -> dict:
        return self.pets[self.index][1] if self.pets else {"name": "Byte", "animations": {"idle": {"file": "sprites/idle.png", "frames": 1, "fps": 1}}}
    @property
    def reactions(self) -> dict:
        return self.pet.get("reactions", {})
    def _get_state(self): return self._state
    def _get_visible(self): return self._visible
    def _get_name(self): return self.pet.get("name", "Byte")
    def _get_source(self):
        folder = self.pets[self.index][0] if self.pets else ROOT / "pets" / "byte"
        anim = self.pet.get("animations", {}).get(self._state) or self.pet["animations"].get("idle", {})
        return QUrl.fromLocalFile(str(folder / anim.get("file", "sprites/idle.png"))).toString()
    state = Property(str, _get_state, notify=stateChanged)
    visible = Property(bool, _get_visible, notify=visibleChanged)
    name = Property(str, _get_name, notify=petChanged)
    source = Property(str, _get_source, notify=stateChanged)
    @Slot(str)
    def react(self, event: str, animation: str) -> None:
        available = self.pet.get("animations", {})
        self._state = animation if animation in available else "idle"
        self.stateChanged.emit()
        QTimer.singleShot(1300, self.return_idle)
    @Slot()
    def return_idle(self):
        self._state = "idle"
        self.stateChanged.emit()
    @Slot()
    def random_action(self):
        if self._visible and random.random() < 0.30:
            state = random.choice(["walk", "sit", "idle"])
            self.events.publish("wander", state, 1)
            self.events.dispatch_next()
    @Slot()
    def toggle(self):
        self._visible = not self._visible
        self.visibleChanged.emit()
    @Slot()
    def nextPet(self):
        if self.pets:
            self.index = (self.index + 1) % len(self.pets)
            self.petChanged.emit(); self.stateChanged.emit()
    @Slot()
    def petClicked(self):
        self.events.publish("pet_clicked", self.reactions.get("pet_clicked", "happy"), 6)
        self.events.dispatch_next()
    @Slot(float, float)
    def move(self, x: float, y: float):
        screens = QGuiApplication.screens()
        screen = next((s for s in screens if s.geometry().contains(int(x), int(y))), QGuiApplication.primaryScreen())
        bounds = screen.availableGeometry()
        return min(max(x, bounds.left()), bounds.right()-90), min(max(y, bounds.top()), bounds.bottom()-110)

    @Slot(str)
    def setPreference(self, key: str):
        self.settings.set(key, True)
    @Slot(str)
    def importPackage(self, path: str):
        from .pets.importer import import_pet
        try:
            import_pet(Path(path), self.manager.user_root)
            self.pets = self.manager.discover()
            self.petChanged.emit(); self.stateChanged.emit()
        except Exception as exc:
            log.warning("Pet import failed: %s", exc)
    @Slot(str)
    def exportPackage(self, path: str):
        from .pets.importer import export_pet
        if self.pets:
            export_pet(self.pets[self.index][0], Path(path))
    @Slot(str, str)
    def createPet(self, name: str, author: str):
        """Create a valid custom pet using replaceable bundled starter art."""
        import shutil
        import re
        safe_id = re.sub(r"[^a-z0-9_-]+", "-", name.lower()).strip("-") or "new-pet"
        target = self.manager.user_root / safe_id
        if target.exists():
            return
        shutil.copytree(ROOT / "pets" / "byte", target)
        data = json.loads((target / "pet.json").read_text(encoding="utf-8"))
        data.update(id=safe_id, name=name.strip() or "My Pet", author=author.strip() or "You")
        (target / "pet.json").write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        self.pets = self.manager.discover(); self.index = next((i for i, (_, p) in enumerate(self.pets) if p["id"] == safe_id), 0)
        self.petChanged.emit(); self.stateChanged.emit()
    @Slot(str, name="notifyEvent")
    def notify_event(self, name: str):
        if name in {"window_opened", "window_closed", "active_window_changed"}:
            animation = self.reactions.get(name, "surprised" if name == "window_opened" else "idle")
            self.events.publish(name, animation, 4)
            self.events.dispatch_next()


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("DeskBuddy")
    app.setQuitOnLastWindowClosed(False)
    controller = Controller()
    engine = QQmlApplicationEngine()
    engine.rootContext().setContextProperty("buddy", controller)
    engine.load(QUrl.fromLocalFile(str(ROOT / "qml" / "Main.qml")))
    if not engine.rootObjects():
        return 1
    tray = QSystemTrayIcon()
    tray.setToolTip("DeskBuddy — " + controller.name)
    menu = QMenu()
    toggle = menu.addAction("Показать / скрыть")
    toggle.triggered.connect(controller.toggle)
    menu.addAction("Следующий питомец").triggered.connect(controller.nextPet)
    menu.addAction("Открыть настройки").triggered.connect(lambda: engine.rootObjects()[0].raise_())
    menu.addAction("Завершить").triggered.connect(app.quit)
    tray.setContextMenu(menu)
    if QSystemTrayIcon.isSystemTrayAvailable():
        tray.show()
    return app.exec()

if __name__ == "__main__":
    raise SystemExit(main())
