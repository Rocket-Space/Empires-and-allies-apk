from __future__ import annotations

import hashlib
import json
from pathlib import Path

from symbols import ROOT, export_symbol, load_swf

ROAD_SWF = "assets/game/roads/roads.swf"
TARGET = ROOT / "android-native" / "app" / "src" / "main" / "assets" / "roads"

JUNCTION_SYMBOLS = {
    0: "road_X_SW.png",
    1: "road_corner_N.png",
    2: "road_corner_W.png",
    3: "road_corner_S.png",
    4: "road_corner_E.png",
    5: "road_t_NE.png",
    6: "road_t_SE.png",
    7: "road_t_SW.png",
    8: "road_t_NW.png",
    9: "road_X_SW.png",
    10: "road_straight_SW.png",
    11: "road_straight_SE.png",
    12: "road_end_SW.png",
    13: "road_end_NW.png",
    14: "road_end_NE.png",
    15: "road_end_SE.png",
}

DECORATION_SYMBOLS = ["road_bricks_beige.png", "road_bricks_pink.png", "road_bricks_red.png"]


def main() -> int:
    path, swf = load_swf(ROAD_SWF)
    manifest = {"swf": ROAD_SWF, "source": None, "sha256": None, "junctions": {}, "decorations": {}}
    if swf is None:
        print("roads.swf not found")
        return 1
    manifest["source"] = path.relative_to(ROOT).as_posix()
    manifest["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
    for index, symbol in JUNCTION_SYMBOLS.items():
        result = export_symbol(swf, symbol, TARGET)
        manifest["junctions"][str(index)] = result or {"symbol": symbol, "status": "missing_symbol"}
    for symbol in DECORATION_SYMBOLS:
        result = export_symbol(swf, symbol, TARGET)
        manifest["decorations"][symbol] = result or {"symbol": symbol, "status": "missing_symbol"}
    TARGET.mkdir(parents=True, exist_ok=True)
    (TARGET / "manifest.json").write_text(json.dumps(manifest, indent=1))
    print(json.dumps({k: v["status"] for k, v in manifest["junctions"].items()}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
