from __future__ import annotations

import argparse
import difflib
import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "extract"))

from swf import iter_tags, read_swf

COLORS = ("White", "Yellow", "Red", "Blue", "Green", "Orange", "Purple", "Black", "Pink", "Cyan")
MAX_FAMILY = 24


def colorless(name: str) -> str:
    result = name
    for color in COLORS:
        result = result.replace(color, "COLOR")
    return result


def parse_cell(raw: str) -> tuple[int, int] | None:
    parts = raw.split(",")
    if len(parts) < 2:
        return None
    try:
        return int(parts[0]), int(parts[1])
    except ValueError:
        return None


def sprite_info(payload: bytes) -> dict:
    placed: set[int] = set()
    instance_names: set[str] = set()
    labels: set[str] = set()
    frames = 0
    for tag in iter_tags(payload):
        if tag.code == 1:
            frames += 1
        elif tag.code in (26, 70):
            flags = tag.payload[0]
            offset = 3
            if flags & 0x02:
                placed.add(int.from_bytes(tag.payload[offset:offset + 2], "little"))
                offset += 2
            if flags & 0x04:
                bits = 5 * 0
            if flags & 0x20:
                text = tag.payload[offset:]
                name = text.split(b"\0")[0].decode("utf-8", "replace")
                if name:
                    instance_names.add(name)
        elif tag.code == 4:
            placed.add(int.from_bytes(tag.payload[2:4], "little"))
        elif tag.code == 43:
            label = tag.payload.split(b"\0")[0].decode("utf-8", "replace")
            if label:
                labels.add(label)
    return {"children": sorted(placed), "instance_names": sorted(instance_names), "labels": sorted(labels), "frames": frames}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--index", default=str(ROOT / "build" / "visual-catalog" / "symbol-index.json"))
    parser.add_argument("--fx-manifest", default=str(ROOT / "docs" / "phase4" / "manifests" / "fx-manifest.json"))
    parser.add_argument("--out", default=str(ROOT / "build" / "visual-catalog" / "fx-cross-search.json"))
    args = parser.parse_args()
    index = json.loads(Path(args.index).read_text())
    fx_manifest = json.loads(Path(args.fx_manifest).read_text())
    targets = sorted(name for name, entry in fx_manifest["animations"].items() if entry.get("status") == "missing_swf")
    files = index["files"]
    by_name: dict[str, list[dict]] = defaultdict(list)
    for record in files:
        for name, tag_id, kind in record["symbols"]:
            by_name[name].append({"file": record["file"], "id": tag_id, "kind": kind, "sha256": record["sha256"]})
    lower_names = {name.lower(): name for name in by_name}
    railgun_names = sorted(name for name in by_name if "railgun" in name.lower())
    import_refs: dict[str, list[dict]] = defaultdict(list)
    for record in files:
        for table in record["imports"]:
            for name, tag_id in table["symbols"]:
                import_refs[name].append({"file": record["file"], "url": table["url"], "id": tag_id})
    target_data = {}
    summary = defaultdict(int)
    for target in targets:
        exact = by_name.get(target, [])
        insensitive = by_name.get(lower_names.get(target.lower(), ""), []) if not exact else []
        imported = import_refs.get(target, [])
        family = []
        for candidate in railgun_names:
            if candidate == target:
                continue
            ratio = difflib.SequenceMatcher(None, target, candidate).ratio()
            same_structure = colorless(target) == colorless(candidate)
            if ratio >= 0.72 or same_structure:
                family.append((round(ratio, 4), same_structure, candidate))
        family.sort(reverse=True)
        family_entries = []
        for ratio, same_structure, candidate in family[:MAX_FAMILY]:
            for location in by_name[candidate][:4]:
                family_entries.append({
                    "name": candidate,
                    "similarity": ratio,
                    "same_structure_different_color": same_structure,
                    **location,
                })
        status = "NOT_FOUND_IN_REPOSITORY"
        if exact:
            status = "EXACT_NAME_MATCH"
        elif imported:
            status = "IMPORT_REFERENCE_ONLY"
        elif family_entries:
            status = "CANDIDATES_ONLY"
        summary[status] += 1
        target_data[target] = {
            "exact_status": "EXACT_NAME_MATCH" if exact else "NOT_FOUND_IN_REPOSITORY",
            "declared_url": fx_manifest["animations"][target].get("url"),
            "declared_swf": (fx_manifest["animations"][target].get("url") or "").split(".swf/")[0].split("/")[-1] + ".swf",
            "exact_matches": exact,
            "case_insensitive_matches": insensitive,
            "import_references": imported,
            "family_candidates": family_entries,
            "status": status,
        }
    targeted_swfs = sorted({
        entry["file"]
        for name in railgun_names
        for entry in by_name[name]
    })
    dependency_hits = []
    frame_label_hits = []
    instance_hits = []
    for path in targeted_swfs:
        swf = read_swf(ROOT / path)
        exported = {tag_id: name for tag_id, name in swf.symbols()}
        family_ids = {tag_id for tag_id, name in exported.items() if "railgun" in name.lower()}
        sprites = {}
        for tag in swf.tags:
            if tag.code == 39 and len(tag.payload) >= 4:
                sprite_id = int.from_bytes(tag.payload[:2], "little")
                info = sprite_info(tag.payload[4:])
                sprites[sprite_id] = info
                for label in info["labels"]:
                    if any(token in label.lower() for token in ("railgun", "plant_railgun")):
                        frame_label_hits.append({"file": path, "sprite": sprite_id, "label": label})
                for name in info["instance_names"]:
                    if "railgun" in name.lower():
                        instance_hits.append({"file": path, "sprite": sprite_id, "instance": name})
        unnamed = [sid for sid in sprites if sid not in exported]
        for sprite_id in unnamed:
            closure = set()
            frontier = list(sprites[sprite_id]["children"])
            for _ in range(5):
                next_frontier = []
                for child in frontier:
                    if child in closure:
                        continue
                    closure.add(child)
                    if child in sprites:
                        next_frontier.extend(sprites[child]["children"])
                frontier = next_frontier
            matched = sorted(closure & family_ids)
            if matched:
                dependency_hits.append({
                    "file": path,
                    "sprite": sprite_id,
                    "frames": sprites[sprite_id]["frames"],
                    "matched": [{"id": tag_id, "name": exported[tag_id]} for tag_id in matched[:8]],
                })
    weapon_fx = {}
    for record in files:
        if Path(record["file"]).name != "Weapon_FX.swf":
            continue
        railgun = sorted(
            ({"id": tag_id, "name": name, "kind": kind} for name, tag_id, kind in record["symbols"] if "railgun" in name.lower()),
            key=lambda entry: entry["name"],
        )
        weapon_fx[record["file"]] = {
            "sha256": record["sha256"],
            "bytes": record["bytes"],
            "railgun_symbols": railgun,
        }
    result = {
        "targets": len(targets),
        "summary": dict(sorted(summary.items())),
        "swf_indexed": index["swf_count"],
        "unique_swf_hashes": index["unique_hashes"],
        "exported_symbols": index["symbols"],
        "import_tables": index["imports"],
        "railgun_named_symbols": len(railgun_names),
        "weapon_fx": weapon_fx,
        "targets_detail": target_data,
        "unnamed_sprite_dependencies": dependency_hits,
        "frame_labels": frame_label_hits,
        "instance_names": instance_hits,
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=1))
    print(json.dumps({key: value for key, value in result.items() if key not in ("targets_detail", "unnamed_sprite_dependencies", "weapon_fx")}, indent=1))
    print(json.dumps({"weapon_fx_railgun": {path: len(info["railgun_symbols"]) for path, info in weapon_fx.items()}}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
