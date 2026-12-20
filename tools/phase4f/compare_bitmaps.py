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

BITMAP_TAGS = {6, 20, 21, 35, 36}


def bitmap_index(path):
    swf = read_swf(path)
    names = {tag_id: name for tag_id, name in swf.symbols()}
    images = {}
    for tag in swf.tags:
        if tag.code in BITMAP_TAGS and len(tag.payload) >= 2:
            tag_id = struct.unpack_from("<H", tag.payload, 0)[0]
            images[names.get(tag_id, f"id_{tag_id}")] = hashlib.sha256(tag.payload).hexdigest()
    return images


def main():
    parser = argparse.ArgumentParser(description="Compara el contenido binario de las imagenes de dos SWF")
    parser.add_argument("--pairs", nargs="+", required=True, help="ruta_recuperada:ruta_local")
    parser.add_argument("--output", default="recovery/cdn/references/bitmap-comparison.json")
    args = parser.parse_args()

    results = []
    for pair in args.pairs:
        recovered, local = pair.split(":", 1)
        first = bitmap_index(Path(recovered))
        second = bitmap_index(Path(local))
        shared = set(first) & set(second)
        identical = {name for name in shared if first[name] == second[name]}
        results.append({
            "recovered": recovered,
            "local": local,
            "recovered_images": len(first),
            "local_images": len(second),
            "shared_symbols": len(shared),
            "identical_payloads": len(identical),
            "different_payloads": sorted(shared - identical),
            "only_recovered": sorted(set(first) - set(second)),
            "only_local": sorted(set(second) - set(first)),
            "content_identical": len(shared) == len(first) == len(second) and len(identical) == len(shared),
        })
    Path(args.output).write_text(json.dumps(results, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    for result in results:
        print(result["recovered"], "<->", result["local"], "shared", result["shared_symbols"], "identical", result["identical_payloads"], "content_identical", result["content_identical"])


if __name__ == "__main__":
    main()
