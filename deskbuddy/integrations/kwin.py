"""Best-effort KWin event bridge; Wayland window geometry stays KWin-owned."""
from __future__ import annotations
import logging
from PySide6.QtCore import QObject, QProcess, Signal

log = logging.getLogger(__name__)


class KWinBridge(QObject):
    event = Signal(str)

    def __init__(self) -> None:
        super().__init__()
        self.process: QProcess | None = None

    def install_script(self) -> bool:
        """Install the bundled KWin script through the Plasma 6 DBus API."""
        script = str(__import__("pathlib").Path(__file__).resolve().parents[2] / "kwin" / "deskbuddy-events.js")
        self.process = QProcess(self)
        self.process.start("qdbus6", ["org.kde.KWin", "/Scripting", "org.kde.kwin.Scripting.loadScript", script, "deskbuddy"])
        if not self.process.waitForStarted(500):
            log.info("qdbus6 unavailable; desktop window events disabled")
            return False
        return self.process.waitForFinished(1500) and self.process.exitCode() == 0
