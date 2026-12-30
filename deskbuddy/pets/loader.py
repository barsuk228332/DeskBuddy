"""Load and validate data-only pet definitions."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any


class PetError(ValueError):
    pass


def load_pet(folder: Path) -> dict[str, Any]:
    config_path = folder / "pet.json"
    try:
        data = json.loads(config_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise PetError(f"Cannot read {config_path}: {exc}") from exc
    if not isinstance(data, dict) or data.get("schema_version") != 1:
        raise PetError("pet.json must use schema_version 1")
    if not isinstance(data.get("id"), str) or not data["id"].strip():
        raise PetError("Pet id is required")
    animations = data.get("animations")
    if not isinstance(animations, dict) or "idle" not in animations:
        raise PetError("At least an idle animation is required")
    for name, animation in animations.items():
        if not isinstance(animation, dict):
            raise PetError(f"Animation {name} must be an object")
        rel = animation.get("file")
        if not isinstance(rel, str):
            raise PetError(f"Animation {name} needs a file")
        path = (folder / rel).resolve()
        if folder.resolve() not in path.parents or not path.is_file():
            raise PetError(f"Animation resource is missing or unsafe: {rel}")
        frames, fps = animation.get("frames", 1), animation.get("fps", 6)
        if not isinstance(frames, int) or frames < 1 or not isinstance(fps, (int, float)) or fps <= 0:
            raise PetError(f"Invalid frames or fps for {name}")
    return data
