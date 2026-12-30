"""Safe .deskpet ZIP import and export."""
from __future__ import annotations
import zipfile
from pathlib import Path, PurePosixPath
from .loader import load_pet

MAX_ARCHIVE = 25 * 1024 * 1024
MAX_FILES = 256


def import_pet(archive: Path, destination: Path) -> Path:
    if archive.stat().st_size > MAX_ARCHIVE:
        raise ValueError("Pet archive exceeds 25 MiB")
    with zipfile.ZipFile(archive) as zf:
        infos = zf.infolist()
        if len(infos) > MAX_FILES or sum(x.file_size for x in infos) > MAX_ARCHIVE:
            raise ValueError("Pet archive is too large")
        for info in infos:
            p = PurePosixPath(info.filename)
            if p.is_absolute() or ".." in p.parts or not p.parts:
                raise ValueError("Unsafe path in pet archive")
            if info.is_dir():
                continue
            if p.suffix.lower() not in {".json", ".png"}:
                raise ValueError("Pet packages may contain only JSON and PNG data")
        destination.mkdir(parents=True, exist_ok=True)
        target = destination / archive.stem
        target.mkdir(parents=True, exist_ok=True)
        zf.extractall(target)
    try:
        load_pet(target)
    except Exception:
        import shutil
        shutil.rmtree(target, ignore_errors=True)
        raise
    return target


def export_pet(folder: Path, archive: Path) -> None:
    load_pet(folder)
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as zf:
        for path in folder.rglob("*"):
            if path.is_file():
                zf.write(path, path.relative_to(folder).as_posix())
