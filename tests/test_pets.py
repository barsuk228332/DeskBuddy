import json
import zipfile
from pathlib import Path
import pytest
from deskbuddy.pets.loader import load_pet, PetError
from deskbuddy.pets.importer import import_pet


def minimal_pet(root: Path):
    (root / "sprites").mkdir(parents=True)
    (root / "sprites" / "idle.png").write_bytes(b"not decoded by schema loader")
    (root / "pet.json").write_text(json.dumps({"schema_version": 1, "id": "test", "name": "Test", "animations": {"idle": {"file": "sprites/idle.png", "frames": 1, "fps": 4}}}))


def test_load_pet_requires_idle(tmp_path):
    minimal_pet(tmp_path)
    assert load_pet(tmp_path)["id"] == "test"
    data = json.loads((tmp_path / "pet.json").read_text())
    data["animations"] = {}
    (tmp_path / "pet.json").write_text(json.dumps(data))
    with pytest.raises(PetError):
        load_pet(tmp_path)


def test_loader_blocks_parent_path(tmp_path):
    minimal_pet(tmp_path)
    data = json.loads((tmp_path / "pet.json").read_text())
    data["animations"]["idle"]["file"] = "../outside.png"
    (tmp_path / "pet.json").write_text(json.dumps(data))
    with pytest.raises(PetError):
        load_pet(tmp_path)


def test_import_blocks_zip_slip(tmp_path):
    archive = tmp_path / "evil.deskpet"
    with zipfile.ZipFile(archive, "w") as zf:
        zf.writestr("../escaped", "bad")
    with pytest.raises(ValueError):
        import_pet(archive, tmp_path / "pets")
    assert not (tmp_path / "escaped").exists()
