"""Persistent, XDG-backed preferences."""
from PySide6.QtCore import QSettings


class Settings:
    def __init__(self) -> None:
        self._settings = QSettings("DeskBuddy", "DeskBuddy")

    def get(self, key: str, default: object = None) -> object:
        return self._settings.value(key, default)

    def set(self, key: str, value: object) -> None:
        self._settings.setValue(key, value)

    def boolean(self, key: str, default: bool) -> bool:
        return self._settings.value(key, default, type=bool)

    def number(self, key: str, default: float) -> float:
        return self._settings.value(key, default, type=float)

