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
from symbols import decode_bitmap  # noqa: E402

BITMAP_TAGS = {6, 20, 21, 35, 36}


def components(path):
    swf = read_swf(path)
    names = {tag_id: name for tag_id, name in swf.symbols()}
    result = {}
    for tag in swf.tags:
        if tag.code not in BITMAP_TAGS or len(tag.payload) < 2:
            continue
        tag_id = struct.unpack_from("<H", tag.payload, 0)[0]
        data = decode_bitmap(swf, tag)
        entry = {}
        if "jpeg" in data:
            entry["jpeg"] = hashlib.sha256(data["jpeg"]).hexdigest()
        if "alpha" in data:
            entry["alpha"] = hashlib.sha256(data["alpha"]).hexdigest()
        if "png" in data:
            entry["png"] = hashlib.sha256(data["png"]).hexdigest()
        result[names.get(tag_id, f"id_{tag_id}")] = entry
    return result


def main():
    parser = argparse.ArgumentParser(description="Compara el contenido decodificado de imagenes SWF")
    parser.add_argument("--pairs", nargs="+", required=True, help="recuperado:local")
    parser.add_argument("--output", default="recovery/phase4g/extracted/bitmap-content-comparison.json")
    args = parser.parse_args()
    results = []
    for pair in args.pairs:
        recovered, local = pair.split(":", 1)
        first = components(ROOT / recovered)
        second = components(ROOT / local)
        shared = set(first) & set(second)
        equal = {name for name in shared if first[name] == second[name]}
        results.append({
            "recovered": recovered,
            "local": local,
            "recovered_images": len(first),
            "local_images": len(second),
            "shared_symbols": len(shared),
            "identical_decoded_content": len(equal),
            "different_decoded_content": sorted(shared - equal),
            "only_recovered": sorted(set(first) - set(second)),
            "only_local": sorted(set(second) - set(first)),
        })
    (ROOT / args.output).write_text(json.dumps(results, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    for result in results:
        print(result["recovered"], "<->", result["local"], "compartidos", result["shared_symbols"], "identicos", result["identical_decoded_content"])


if __name__ == "__main__":
    main()
