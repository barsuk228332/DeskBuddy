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

`fps` accepts positive integer or fractional values. For example, `1.5` FPS is preserved as 1.5 and scheduled at approximately 667 ms per frame. `rest` may point to the `sit` sprite sheet and `explore` may point to `walk`; these are ordinary animation aliases and do not require duplicated artwork. The built-in Byte keeps the stable package id `byte`, so its artwork and metadata can be replaced without breaking saved selections or existing reactions.
