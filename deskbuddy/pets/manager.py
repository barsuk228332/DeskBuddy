"""Discover user and bundled pets."""
from pathlib import Path
from PySide6.QtCore import QStandardPaths
from .loader import PetError, load_pet


class PetManager:
    def __init__(self, bundled: Path) -> None:
        root = Path(QStandardPaths.writableLocation(QStandardPaths.StandardLocation.GenericDataLocation)) / "deskbuddy" / "pets"
        self.user_root = root
        self.bundled = bundled
        root.mkdir(parents=True, exist_ok=True)

    def discover(self) -> list[tuple[Path, dict]]:
        found = []
        for root in (self.bundled, self.user_root):
            if not root.exists():
                continue
            for folder in root.iterdir():
                if folder.is_dir():
                    try:
                        found.append((folder, load_pet(folder)))
                    except PetError:
                        continue
        return found
