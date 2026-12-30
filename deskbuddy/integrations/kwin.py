"""KWin 6 scripting API bridge through the session D-Bus."""
from __future__ import annotations

import logging
from pathlib import Path
import site
import sysconfig

from PySide6.QtCore import QObject, Signal
from PySide6.QtDBus import QDBusConnection, QDBusInterface, QDBusMessage

log = logging.getLogger(__name__)


class KWinBridge(QObject):
    event = Signal(str)

    def __init__(self) -> None:
        super().__init__()
        self.available = False
        self.last_error = ""
        self.bus = QDBusConnection.sessionBus()
        self.interface = QDBusInterface("org.kde.KWin", "/Scripting", "org.kde.kwin.Scripting", self.bus)

    def _script_path(self) -> Path:
        candidates = (
            Path(__file__).resolve().parents[2] / "kwin" / "deskbuddy-events.js",
            Path(sysconfig.get_path("data")) / "share" / "deskbuddy" / "kwin" / "deskbuddy-events.js",
            Path(site.getuserbase()) / "share" / "deskbuddy" / "kwin" / "deskbuddy-events.js",
        )
        return next((candidate for candidate in candidates if candidate.is_file()), candidates[0])

    def install_script(self) -> bool:
        script = self._script_path()
        if not script.is_file():
            self.last_error = f"KWin script not found: {script}"
            log.warning(self.last_error)
            return False
        if not self.bus.isConnected():
            self.last_error = "No session D-Bus connection"
            log.warning("KWin integration unavailable: %s", self.last_error)
            return False
        if not self.interface.isValid():
            self.last_error = self.interface.lastError().message()
            log.warning("KWin scripting service unavailable: %s", self.last_error)
            return False
        loaded = self.interface.call("loadScript", str(script), "deskbuddy")
        if loaded.type() == QDBusMessage.MessageType.ErrorMessage:
            self.last_error = loaded.errorMessage()
            log.warning("Could not load KWin script: %s", self.last_error)
            return False
        started = self.interface.call("start")
        if started.type() == QDBusMessage.MessageType.ErrorMessage:
            self.last_error = started.errorMessage()
            log.warning("Could not start KWin script: %s", self.last_error)
            return False
        self.available = True
        script_id = loaded.arguments()[0] if loaded.arguments() else "unknown"
        log.info("KWin script loaded and started (id %s)", script_id)
        return True

    def stop_script(self) -> None:
        if not self.available or not self.interface.isValid():
            return
        result = self.interface.call("unloadScript", "deskbuddy")
        if result.type() == QDBusMessage.MessageType.ErrorMessage:
            log.warning("Could not unload DeskBuddy KWin script: %s", result.errorMessage())
