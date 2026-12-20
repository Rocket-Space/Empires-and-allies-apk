#!/usr/bin/env python3
import argparse
import hashlib
import json
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "extract"))

from swf import read_swf  # noqa: E402

SELECTED = {
    "minGameTrack": "music",
    "EA.mp3": "music",
    "railgun_fire.mp3": "sfx",
    "railgun_miss_ground.mp3": "sfx",
    "missile_launch.mp3": "sfx",
    "button.mp3": "sfx",
    "button_click1.mp3": "sfx",
    "click_house.mp3": "sfx",
    "click_generic_structure1.mp3": "sfx",
}


def main():
    parser = argparse.ArgumentParser(description="Extrae una seleccion pequena y documentada de sonidos originales")
    parser.add_argument("--inventory", default="recovery/phase4i/audio/audio_inventory.json")
    parser.add_argument("--output", default="android-native/app/src/main/assets/audio")
    args = parser.parse_args()

    inventory = json.loads((ROOT / args.inventory).read_text(encoding="utf-8"))["entries"]
    chosen = {}
    for entry in inventory:
        if entry["symbol"] not in SELECTED:
            continue
        if "sol_assets_octdict" not in entry["swf"]:
            continue
        chosen.setdefault(entry["symbol"], entry)
    output = ROOT / args.output
    output.mkdir(parents=True, exist_ok=True)
    manifest = []
    seen = set()
    for symbol, entry in sorted(chosen.items()):
        if entry["data_sha256"] in seen:
            continue
        seen.add(entry["data_sha256"])
        swf = read_swf(ROOT / entry["swf"])
        data = None
        for tag in swf.tags:
            if tag.code == 14 and len(tag.payload) >= 7 and struct.unpack_from("<H", tag.payload, 0)[0] == entry["sound_id"]:
                data = tag.payload[7:]
                break
        if data is None:
            continue
        category = SELECTED[symbol]
        name = symbol if symbol.lower().endswith(".mp3") else f"{symbol}.mp3"
        target = output / category / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        manifest.append({
            "symbol": symbol,
            "category": category,
            "file": target.relative_to(ROOT / "android-native/app/src/main/assets").as_posix(),
            "source_swf": entry["swf"],
            "sound_id": entry["sound_id"],
            "format": entry["format"],
            "duration_s": entry["duration_s"],
            "sha256": hashlib.sha256(data).hexdigest(),
            "md5": hashlib.md5(data).hexdigest(),
        })
    (output / "manifest.json").write_text(json.dumps(manifest, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"extracted": len(manifest), "music": sum(1 for item in manifest if item["category"] == "music")}))


if __name__ == "__main__":
    main()
