from __future__ import annotations

import json
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SETTINGS = ROOT / "mods" / "gameRevision_107829_settings" / "assets" / "29oct2012"
ASSETS = ROOT / "android-native" / "app" / "src" / "main" / "assets"
TARGET = ASSETS / "game-data"
TERRAIN_MANIFEST = ASSETS / "terrain" / "manifest.json"
ROADS_MANIFEST = ASSETS / "roads" / "manifest.json"


def main() -> int:
    root = ET.parse(SETTINGS / "gameSettings.xml").getroot()
    farm_size = None
    for node in root.iter():
        if node.tag == "settings":
            farm_size = node.get("farmSize")
    terrain_manifest = json.loads(TERRAIN_MANIFEST.read_text())
    roads_manifest = json.loads(ROADS_MANIFEST.read_text())
    islands = []
    for island in root.findall(".//islands/island"):
        tiles = []
        for tile in island.findall("tile"):
            x, y = tile.get("pos").split(",")
            tiles.append({"x": int(x), "y": int(y), "type": tile.get("type")})
        islands.append({
            "name": island.get("name"),
            "code": island.get("code"),
            "tileset": island.get("tileset"),
            "water": "Water" in (island.get("name") or ""),
            "avatar": island.get("avatarPos"),
            "tiles": tiles,
        })
    terrain = {
        "cell_size": 64,
        "map_size": int(farm_size or 112),
        "tile_span": 4,
        "tilesets": terrain_manifest["tilesets"],
        "islands": islands,
    }
    roads = {
        "cell_size": 64,
        "junctions": roads_manifest["junctions"],
        "decorations": roads_manifest["decorations"],
    }
    TARGET.mkdir(parents=True, exist_ok=True)
    (TARGET / "terrain.json").write_text(json.dumps(terrain, separators=(",", ":")))
    (TARGET / "roads.json").write_text(json.dumps(roads, separators=(",", ":")))
    print(f"islas: {len(islands)}")
    print(f"tiles de terreno: {sum(len(i['tiles']) for i in islands)}")
    print(f"mapa: {terrain['map_size']} celdas")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
