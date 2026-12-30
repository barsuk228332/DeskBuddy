# DeskBuddy pet package format

A package is a folder or `.deskpet` ZIP archive containing `pet.json` and PNG image data. Packages are never executed as code.

```json
{
  "schema_version": 1,
  "id": "example",
  "name": "Example",
  "author": "You",
  "version": "1.0.0",
  "description": "A little companion",
  "icon": "icon.png",
  "size": 96,
  "animations": {
    "idle": {"file": "sprites/idle.png", "frames": 4, "fps": 6, "loop": true}
  },
  "reactions": {"window_opened": "surprised", "pet_clicked": "happy"}
}
```

`idle` is required. `file` paths must stay inside the package and refer to existing PNG files. Sprite sheets are horizontal strips with the declared number of equal-width frames. Animation entries may also point to a single PNG frame. Reaction keys are event names; unknown or unavailable animations fall back to idle. Import rejects absolute/parent paths, files other than JSON/PNG, archives over 25 MiB and archives with over 256 entries.
