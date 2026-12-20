from __future__ import annotations

import argparse
import difflib
import hashlib
import json
import re
import struct
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "extract"))

from swf import TAG_NAMES, _decompress, read_swf

BITMAP_TAGS = {6, 20, 21, 35, 36}
SPRITE_TAGS = {39}
SHAPE_TAGS = {2, 22, 32, 83}
MORPH_TAGS = {46, 84}
TEXT_TAGS = {10, 11, 33, 37, 48, 75, 91}
SWF_REF = re.compile(r"([A-Za-z0-9_./\\-]+\.swf)", re.IGNORECASE)
ASSET_REF = re.compile(r"assets/[^\"\s<>]+?\.swf/[^\"\s<>]+", re.IGNORECASE)
RAILGUN = re.compile(r"railgun", re.IGNORECASE)
PRINTABLE = re.compile(rb"[ -~]{4,}")


def parse_imports(payload: bytes, code: int) -> dict:
    end = payload.find(b"\0")
    url = payload[:end].decode("utf-8", "replace") if end >= 0 else ""
    offset = end + 1
    if code == 71:
        offset += 2
    count = int.from_bytes(payload[offset:offset + 2], "little")
    offset += 2
    symbols = []
    for _ in range(count):
        tag_id = int.from_bytes(payload[offset:offset + 2], "little")
        offset += 2
        end = payload.find(b"\0", offset)
        name = payload[offset:end].decode("utf-8", "replace") if end >= 0 else ""
        offset = end + 1
        symbols.append([name, tag_id])
    return {"url": url, "symbols": symbols}


def sprite_names(payload: bytes) -> tuple[set[str], set[str]]:
    from swf import iter_tags
    from swf_render import parse_sprite
    labels: set[str] = set()
    instances: set[str] = set()
    for tag in iter_tags(payload):
        if tag.code == 43:
            label = tag.payload.split(b"\0")[0].decode("utf-8", "replace")
            if label:
                labels.add(label)
    try:
        frames = parse_sprite(payload)
    except Exception:
        frames = []
    for frame in frames:
        for entry in frame:
            if entry.name:
                instances.add(entry.name)
    return labels, instances


def as3_classes(directory: Path | None) -> dict:
    if directory is None or not directory.exists():
        return {}
    classes = {}
    for path in sorted(directory.rglob("*.as")):
        text = path.read_text(encoding="utf-8", errors="replace")
        package_match = re.search(r"\bpackage\s+([\w.]+)", text)
        package = package_match.group(1) if package_match else ""
        name = path.stem
        full = f"{package}::{name}" if package else name
        classes[full] = {
            "file": path.relative_to(directory).as_posix(),
            "functions": len(re.findall(r"\bfunction\s+\w+", text)),
            "lines": text.count("\n") + 1,
        }
    return classes


def summarize(path: Path, as3: Path | None = None) -> dict:
    raw = path.read_bytes()
    signature = raw[:3].decode("ascii", "replace")
    version = raw[3]
    declared = struct.unpack_from("<I", raw, 4)[0]
    swf = read_swf(path)
    body = _decompress(raw)
    strings = sorted({match.decode("ascii", "replace") for match in PRINTABLE.findall(body)})
    tag_counts = Counter(TAG_NAMES.get(tag.code, str(tag.code)) for tag in swf.walk())
    symbols = swf.symbols()
    bitmap_ids = set()
    sprite_ids = set()
    shape_ids = set()
    morph_ids = set()
    text_ids = set()
    import_tables = []
    for tag in swf.walk():
        if tag.code in BITMAP_TAGS and len(tag.payload) >= 2:
            bitmap_ids.add(int.from_bytes(tag.payload[:2], "little"))
        elif tag.code in SPRITE_TAGS and len(tag.payload) >= 2:
            sprite_ids.add(int.from_bytes(tag.payload[:2], "little"))
        elif tag.code in SHAPE_TAGS and len(tag.payload) >= 2:
            shape_ids.add(int.from_bytes(tag.payload[:2], "little"))
        elif tag.code in MORPH_TAGS and len(tag.payload) >= 2:
            morph_ids.add(int.from_bytes(tag.payload[:2], "little"))
        elif tag.code in TEXT_TAGS and len(tag.payload) >= 2:
            text_ids.add(int.from_bytes(tag.payload[:2], "little"))
        elif tag.code in (57, 71):
            import_tables.append(parse_imports(tag.payload, tag.code))
    symbol_kinds = {}
    for rule, ids in (("bitmap", bitmap_ids), ("sprite", sprite_ids), ("shape", shape_ids), ("morph", morph_ids), ("text", text_ids)):
        for tag_id in ids:
            symbol_kinds[tag_id] = rule
    frame_labels: set[str] = set()
    instance_names: set[str] = set()
    for tag in swf.tags:
        if tag.code == 39 and len(tag.payload) >= 4:
            labels, instances = sprite_names(tag.payload[4:])
            frame_labels |= labels
            instance_names |= instances
    swf_refs = sorted({match for text in strings for match in SWF_REF.findall(text)})
    asset_refs = sorted({match for text in strings for match in ASSET_REF.findall(text)})
    railgun_strings = sorted({text for text in strings if RAILGUN.search(text)})
    railgun_symbols = sorted({name for _, name in symbols if RAILGUN.search(name)})
    railgun_labels = sorted({label for label in frame_labels if RAILGUN.search(label)})
    railgun_instances = sorted({name for name in instance_names if RAILGUN.search(name)})
    classes = as3_classes(as3)
    return {
        "file": path.as_posix(),
        "bytes": len(raw),
        "sha256": hashlib.sha256(raw).hexdigest(),
        "header": {
            "signature": signature,
            "compression": {"FWS": "none", "CWS": "zlib", "ZWS": "lzma"}.get(signature, "unknown"),
            "version": version,
            "declared_length": declared,
        },
        "fps": round(swf.fps, 3),
        "frames": swf.frames,
        "tag_total": sum(tag_counts.values()),
        "tags": dict(sorted(tag_counts.items())),
        "symbols": sorted(
            ({"id": tag_id, "name": name, "kind": symbol_kinds.get(tag_id, "unknown")} for tag_id, name in symbols),
            key=lambda entry: entry["name"]
        ),
        "symbol_count": len(symbols),
        "unique_symbol_names": len({name for _, name in symbols}),
        "character_counts": {
            "bitmap": len(bitmap_ids),
            "sprite": len(sprite_ids),
            "shape": len(shape_ids),
            "morph": len(morph_ids),
            "text": len(text_ids),
        },
        "imports": import_tables,
        "frame_labels": sorted(frame_labels),
        "instance_names": sorted(instance_names),
        "raw": {
            "string_count": len(strings),
            "swf_refs": swf_refs,
            "asset_refs": asset_refs,
            "railgun": railgun_strings,
            "weapon_related": sorted({
                text for text in strings
                if any(token in text for token in ("Weapon_FX", "FXManager", "getFiringFX", "getHitFX", "getFXAnim", "getAnimation"))
            }),
        },
        "as3": {
            "directory": as3.as_posix() if as3 else None,
            "class_count": len(classes),
            "classes": classes,
        },
        "railgun": {
            "symbols": railgun_symbols,
            "strings": railgun_strings,
            "frame_labels": railgun_labels,
            "instance_names": railgun_instances,
        },
    }


def diff_sets(before: set[str], after: set[str]) -> dict:
    added = sorted(after - before)
    removed = sorted(before - after)
    renamed = []
    for name in removed:
        match = difflib.get_close_matches(name, added, n=1, cutoff=0.9)
        if match:
            renamed.append({"from": name, "to": match[0]})
    return {
        "added": added,
        "removed": removed,
        "unchanged": len(before & after),
        "renamed_candidates": renamed,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--first", default="/storage/emulated/0/Empires and allies/ZGame.107829.swf")
    parser.add_argument("--second", default="/storage/emulated/0/Empires and allies/ZGame.109338.swf")
    parser.add_argument("--as3-first", default=str(ROOT / "build" / "revision-audit" / "as3-107829" / "scripts"))
    parser.add_argument("--as3-second", default="/data/data/com.termux/files/usr/tmp/opencode/as3_zgame/scripts")
    parser.add_argument("--out", default=str(ROOT / "docs" / "phase4" / "manifests"))
    args = parser.parse_args()
    out = Path(args.out)
    first_path = Path(args.first)
    second_path = Path(args.second)
    for path in (first_path, second_path):
        if not path.exists():
            print(json.dumps({"error": f"missing {path}"}))
            return 1
    first = summarize(first_path, Path(args.as3_first))
    second = summarize(second_path, Path(args.as3_second))
    (out / "revision-107829.json").write_text(json.dumps(first, indent=1))
    (out / "revision-109338.json").write_text(json.dumps(second, indent=1))
    first_symbols = {entry["name"] for entry in first["symbols"]}
    second_symbols = {entry["name"] for entry in second["symbols"]}
    first_classes = set(first["as3"]["classes"])
    second_classes = set(second["as3"]["classes"])
    class_status = []
    for name in sorted(first_classes | second_classes):
        if name not in first_classes:
            status = "ADDED"
        elif name not in second_classes:
            status = "REMOVED"
        else:
            before = first["as3"]["classes"][name]
            after = second["as3"]["classes"][name]
            status = "MODIFIED" if before["functions"] != after["functions"] else "UNCHANGED"
        class_status.append({"name": name, "status": status})
    first_strings = set()
    second_strings = set()
    diff = {
        "first": {"file": first["file"], "sha256": first["sha256"], "bytes": first["bytes"]},
        "second": {"file": second["file"], "sha256": second["sha256"], "bytes": second["bytes"]},
        "identity": {
            "same_hash": first["sha256"] == second["sha256"],
            "first_repository_path": "mods/gameRevision_107829_swf/assets/ZGame.109338_tracer2.swf",
            "second_repository_path": "assets/ZGame.109338.swf",
            "first_already_in_repository": True,
            "second_already_in_repository": True,
        },
        "header": {"first": first["header"], "second": second["header"]},
        "tag_diff": {
            key: {
                "first": first["tags"].get(key, 0),
                "second": second["tags"].get(key, 0),
                "delta": second["tags"].get(key, 0) - first["tags"].get(key, 0),
            }
            for key in sorted(set(first["tags"]) | set(second["tags"]))
        },
        "symbols": diff_sets(first_symbols, second_symbols),
        "classes": {
            **diff_sets(first_classes, second_classes),
            "by_status": {
                "ADDED": sum(1 for entry in class_status if entry["status"] == "ADDED"),
                "REMOVED": sum(1 for entry in class_status if entry["status"] == "REMOVED"),
                "MODIFIED": sum(1 for entry in class_status if entry["status"] == "MODIFIED"),
                "UNCHANGED": sum(1 for entry in class_status if entry["status"] == "UNCHANGED"),
            },
            "entries": class_status,
        },
        "external_libraries": diff_sets(set(first["raw"]["swf_refs"]), set(second["raw"]["swf_refs"])),
        "railgun": {
            "first": first["railgun"],
            "second": second["railgun"],
            "first_only": sorted(set(first["railgun"]["strings"] + first["railgun"]["symbols"]) - set(second["railgun"]["strings"] + second["railgun"]["symbols"])),
            "second_only": sorted(set(second["railgun"]["strings"] + second["railgun"]["symbols"]) - set(first["railgun"]["strings"] + first["railgun"]["symbols"])),
        },
        "weapon_related": diff_sets(set(first["raw"]["weapon_related"]), set(second["raw"]["weapon_related"])),
    }
    (out / "revision-diff-107829-109338.json").write_text(json.dumps(diff, indent=1))
    print(json.dumps({
        "first_sha": first["sha256"],
        "second_sha": second["sha256"],
        "first_as3_classes": first["as3"]["class_count"],
        "second_as3_classes": second["as3"]["class_count"],
        "first_symbols": first["symbol_count"],
        "second_symbols": second["symbol_count"],
        "classes": diff["classes"]["by_status"],
        "symbols_added": len(diff["symbols"]["added"]),
        "symbols_removed": len(diff["symbols"]["removed"]),
        "railgun_first": first["railgun"],
        "railgun_second": second["railgun"],
        "external_libraries_added": len(diff["external_libraries"]["added"]),
        "external_libraries_removed": len(diff["external_libraries"]["removed"]),
    }, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
