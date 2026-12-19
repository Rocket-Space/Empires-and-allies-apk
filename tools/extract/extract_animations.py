from __future__ import annotations

import json
from pathlib import Path

from symbols import ROOT, export_symbol, load_swf

ASSETS = ROOT / "android-native" / "app" / "src" / "main" / "assets"
TARGET = ASSETS / "animations"


def main() -> int:
    items = json.loads((ASSETS / "game-data" / "island-items.json").read_text())
    animations = json.loads((ASSETS / "game-data" / "animations.json").read_text())
    names = set()
    for item in items:
        for image in item.get("images", []):
            for animation in image.get("animations", []):
                names.add(animation["name"])
    manifest = {}
    counts = {"extracted": 0, "needs_render": 0, "missing": 0}
    for name in sorted(names):
        animation = animations.get(name)
        if not animation or not animation.get("url"):
            manifest[name] = {"status": "missing_definition"}
            counts["missing"] += 1
            continue
        path, swf = load_swf(animation["url"])
        if swf is None:
            manifest[name] = {"status": "missing_swf", "url": animation["url"]}
            counts["missing"] += 1
            continue
        result = export_symbol(swf, animation["symbol"], TARGET)
        if result is None:
            manifest[name] = {"status": "missing_symbol", "url": animation["url"], "source": path.relative_to(ROOT).as_posix()}
            counts["missing"] += 1
            continue
        result["url"] = animation["url"]
        result["source"] = path.relative_to(ROOT).as_posix()
        result["fps"] = animation["fps"]
        result["num_frames"] = animation["num_frames"]
        result["frame_width"] = animation["frame_width"]
        result["frame_height"] = animation["frame_height"]
        result["root"] = animation["root"]
        manifest[name] = result
        counts[result["status"]] = counts.get(result["status"], 0) + 1
    TARGET.mkdir(parents=True, exist_ok=True)
    (TARGET / "manifest.json").write_text(json.dumps(manifest, indent=1))
    print(json.dumps(counts, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
