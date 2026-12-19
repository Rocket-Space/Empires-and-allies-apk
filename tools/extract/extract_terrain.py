from __future__ import annotations

import hashlib
import json
import xml.etree.ElementTree as ET
from pathlib import Path

from symbols import ROOT, export_symbol, load_swf

SETTINGS = ROOT / "mods" / "gameRevision_107829_settings" / "assets" / "29oct2012"
TARGET = ROOT / "android-native" / "app" / "src" / "main" / "assets" / "terrain"


def main() -> int:
    root = ET.parse(SETTINGS / "gameSettings.xml").getroot()
    manifest = {"tilesets": {}}
    counts = {"extracted": 0, "needs_render": 0, "missing": 0}
    for tileset in root.findall(".//tilesets/tileset"):
        name = tileset.get("name")
        url = tileset.get("url")
        path, swf = load_swf(url)
        entry = {"swf": url, "source": None, "sha256": None, "tiles": {}}
        if swf is None:
            for tile in tileset.findall("tile"):
                entry["tiles"][tile.get("type")] = {"status": "missing_swf"}
                counts["missing"] += 1
            manifest["tilesets"][name] = entry
            continue
        entry["source"] = path.relative_to(ROOT).as_posix()
        entry["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
        target = TARGET / name
        for tile in tileset.findall("tile"):
            tile_type = tile.get("type")
            result = export_symbol(swf, f"{tile_type}.png", target)
            if result is None:
                result = {"symbol": f"{tile_type}.png", "status": "missing_symbol"}
                counts["missing"] += 1
            else:
                counts[result["status"]] = counts.get(result["status"], 0) + 1
            result["pattern"] = tile.get("data")
            entry["tiles"][tile_type] = result
        manifest["tilesets"][name] = entry
    TARGET.mkdir(parents=True, exist_ok=True)
    (TARGET / "manifest.json").write_text(json.dumps(manifest, indent=1))
    print(json.dumps(counts, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
