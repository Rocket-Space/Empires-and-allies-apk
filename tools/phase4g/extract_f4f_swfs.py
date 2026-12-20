#!/usr/bin/env python3
import argparse
import hashlib
import json
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "extract"))
sys.path.insert(0, str(ROOT / "tools" / "phase4g"))

from abc_parser import parse_abc  # noqa: E402
from swf import read_swf  # noqa: E402
from symbols import export_symbol, symbol_ids  # noqa: E402


def cstring(payload, offset):
    end = payload.find(b"\0", offset)
    if end < 0:
        return payload[offset:].decode("utf-8", "replace"), len(payload)
    return payload[offset:end].decode("utf-8", "replace"), end + 1


def place_character_ids(tag):
    ids = []
    if tag.code == 26 and len(tag.payload) >= 3:
        flags = tag.payload[0]
        offset = 3
        if flags & 0x02 and offset + 2 <= len(tag.payload):
            ids.append(struct.unpack_from("<H", tag.payload, offset)[0])
    elif tag.code == 70 and len(tag.payload) >= 4:
        flags = struct.unpack_from("<H", tag.payload, 0)[0]
        offset = 4
        if flags & 0x2000:
            _, offset = cstring(tag.payload, offset)
        if flags & 0x02 and offset + 2 <= len(tag.payload):
            ids.append(struct.unpack_from("<H", tag.payload, offset)[0])
    return ids


def inspect(path, output_root):
    swf = read_swf(path)
    names = {tag_id: name for tag_id, name in swf.symbols()}
    target = output_root / path.stem
    images = []
    for symbol in names.values():
        result = export_symbol(swf, symbol, target / "images")
        if result:
            images.append(result)
    sprites = []
    sounds = []
    fonts = []
    for tag in swf.tags:
        if tag.code == 39 and len(tag.payload) >= 4:
            sprite_id, frames = struct.unpack_from("<HH", tag.payload, 0)
            children = []
            for inner in list(read_swf_tags(tag.payload[4:])):
                children.extend(place_character_ids(inner))
            sprites.append({
                "id": sprite_id,
                "frames": frames,
                "children": sorted({names.get(child, f"id_{child}") for child in children}),
                "child_ids": sorted(set(children)),
            })
        elif tag.code == 14 and len(tag.payload) >= 7:
            sound_id, flags = struct.unpack_from("<HB", tag.payload, 0)
            sample_count = struct.unpack_from("<I", tag.payload, 3)[0]
            rate = flags >> 4
            size = flags & 0x03
            kind = (flags >> 1) & 0x03
            record = {"id": sound_id, "rate": rate, "size": size, "kind": kind, "samples": sample_count, "bytes": len(tag.payload) - 7}
            if kind == 2:
                sound_dir = target / "sounds"
                sound_dir.mkdir(parents=True, exist_ok=True)
                sound_path = sound_dir / f"sound_{sound_id}.mp3"
                sound_path.write_bytes(tag.payload[7:])
                record["file"] = sound_path.relative_to(ROOT).as_posix()
            sounds.append(record)
        elif tag.code == 88:
            font_id = struct.unpack_from("<H", tag.payload, 0)[0]
            name, offset = cstring(tag.payload, 2)
            copyright, _ = cstring(tag.payload, offset)
            fonts.append({"id": font_id, "name": name, "copyright": copyright})
    classes = {}
    strings = set()
    for tag in swf.tags:
        if tag.code != 82:
            continue
        abc = parse_abc(tag.payload)
        strings.update(abc["strings"])
        classes.update(abc["classes"])
    libraries = sorted(value for value in strings if value.lower().endswith(".swf"))
    return {
        "source": path.relative_to(ROOT).as_posix(),
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "size": path.stat().st_size,
        "frames": swf.frames,
        "fps": swf.fps,
        "symbols": len(names),
        "images": images,
        "sprites": sprites,
        "sounds": sounds,
        "fonts": fonts,
        "abc_classes": sorted(classes),
        "library_references": libraries,
    }


def read_swf_tags(payload):
    from swf import iter_tags
    return iter_tags(payload)


def main():
    parser = argparse.ArgumentParser(description="Extraccion estatica de los tres SWF de Fase 4F")
    parser.add_argument("--manifest", default="recovery/cdn/manifest.json")
    parser.add_argument("--output", default="recovery/phase4g/extracted")
    args = parser.parse_args()

    manifest = json.loads((ROOT / args.manifest).read_text(encoding="utf-8"))
    swf_entries = [entry for entry in manifest["entries"] if entry["detected_type"] == "swf" and entry["status"] == "recovered"]
    output_root = ROOT / args.output
    output_root.mkdir(parents=True, exist_ok=True)
    results = []
    for entry in swf_entries:
        path = ROOT / "recovery/cdn" / entry["file"]
        result = inspect(path, output_root)
        result["cdn_url"] = entry["original_url"]
        result["manifest_sha256"] = entry["sha256"]
        results.append(result)
    output = {
        "source_manifest": args.manifest,
        "swf_count": len(results),
        "entries": results,
    }
    (output_root / "manifest.json").write_text(json.dumps(output, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    for result in results:
        print(result["source"], "imagenes", len(result["images"]), "sprites", len(result["sprites"]), "sonidos", len(result["sounds"]), "fuentes", len(result["fonts"]), "clases", len(result["abc_classes"]))


if __name__ == "__main__":
    main()
