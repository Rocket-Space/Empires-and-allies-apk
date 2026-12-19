from __future__ import annotations

import json
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SETTINGS = ROOT / "mods" / "gameRevision_107829_settings" / "assets" / "29oct2012"
TARGET = ROOT / "android-native" / "app" / "src" / "main" / "assets" / "game-data"


def symbol_of(url: str | None) -> str | None:
    if not url or ".swf/" not in url:
        return None
    return url.split(".swf/", 1)[1]


def main() -> int:
    root = ET.parse(SETTINGS / "gameSettings.xml").getroot()
    animations = {}
    for node in root.findall(".//animations/image"):
        root_node = node.find("root")
        asset = node.find("asset")
        url = asset.get("url") if asset is not None else None
        animations[node.get("name")] = {
            "name": node.get("name"),
            "num_frames": int(node.get("numFrames") or 0),
            "frame_width": float(node.get("frameWidth") or 0),
            "frame_height": float(node.get("frameHeight") or 0),
            "fps": float(node.get("fps") or 0),
            "root": root_node.get("position") if root_node is not None else "0,0",
            "url": url,
            "symbol": symbol_of(url),
            "loop_count": int(node.get("loopCount")) if node.get("loopCount") else None,
            "do_not_loop": node.get("doNotLoop") == "true",
            "random_start": node.get("randomStart") != "false",
            "pausable": node.get("pausable") == "true",
            "use_last_offset": bool(node.get("useLastOffset")),
            "movie": bool(node.get("movie")),
        }
    TARGET.mkdir(parents=True, exist_ok=True)
    (TARGET / "animations.json").write_text(json.dumps(animations, indent=0))
    print(f"animaciones: {len(animations)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
