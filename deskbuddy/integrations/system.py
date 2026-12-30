"""Low-rate resource monitoring using psutil."""
from __future__ import annotations
import psutil
from PySide6.QtCore import QObject, QTimer, Signal


class ResourceMonitor(QObject):
    event = Signal(str)
    def __init__(self, interval_ms: int = 15000) -> None:
        super().__init__()
        self.timer = QTimer(self)
        self.timer.setInterval(interval_ms)
        self.timer.timeout.connect(self.sample)
        self.timer.start()
    def sample(self) -> None:
        if psutil.cpu_percent(interval=None) > 85:
            self.event.emit("high_cpu")
        if psutil.virtual_memory().percent > 90:
            self.event.emit("high_memory")
