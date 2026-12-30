from pathlib import Path

from PySide6.QtGui import QImageReader

from deskbuddy.animation.timing import frame_interval_ms
from deskbuddy.pets.loader import load_pet


BYTE = Path(__file__).resolve().parents[1] / "pets" / "byte"


def test_byte_deluxe_sheets_and_icon_load():
    pet = load_pet(BYTE)
    assert pet["id"] == "byte"
    expected = {"idle", "walk", "run", "sit", "sleep", "happy", "surprised", "curious", "dragged", "coding"}
    sprite_files = {animation["file"] for animation in pet["animations"].values()}
    assert {Path(name).stem for name in sprite_files} == expected

    for relative_path in sprite_files:
        reader = QImageReader(str(BYTE / relative_path))
        assert reader.canRead(), relative_path
        assert (reader.size().width(), reader.size().height()) == (1024, 256)
        assert not reader.read().isNull(), relative_path

    icon = QImageReader(str(BYTE / pet["icon"]))
    assert icon.canRead()
    assert (icon.size().width(), icon.size().height()) == (256, 256)


def test_byte_animation_rates_and_aliases_are_preserved():
    pet = load_pet(BYTE)
    expected_fps = {
        "idle": 3, "walk": 7, "run": 12, "sit": 2, "sleep": 1.5,
        "happy": 6, "surprised": 6, "curious": 4, "dragged": 6, "coding": 5,
    }
    for state, fps in expected_fps.items():
        assert pet["animations"][state]["fps"] == fps
    assert pet["animations"]["rest"]["file"] == pet["animations"]["sit"]["file"]
    assert pet["animations"]["explore"]["file"] == pet["animations"]["walk"]["file"]
    assert frame_interval_ms(pet["animations"]["sleep"]["fps"]) == 667
