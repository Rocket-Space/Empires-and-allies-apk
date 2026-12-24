#!/usr/bin/env python3
import json
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
EXTRACTED = ROOT / "android-native/app/src/main/assets/extracted"
MANIFEST = EXTRACTED / "manifest.json"


def main():
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    fixed = 0
    for entry in manifest:
        if entry.get("kind") != "sprite-png":
            continue
        for name in entry["files"]:
            if not name.endswith(".alpha.png"):
                continue
            path = EXTRACTED / name
            if not path.is_file():
                continue
            image = Image.open(path)
            if image.mode == "RGBA":
                continue
            alpha = image.convert("L")
            rgba = Image.new("RGBA", alpha.size, (255, 255, 255, 255))
            rgba.putalpha(alpha)
            rgba.save(path, optimize=True)
            fixed += 1
    print(f"alpha PNGs converted to RGBA: {fixed}")


if __name__ == "__main__":
    main()
