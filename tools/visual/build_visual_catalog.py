from __future__ import annotations

import json
import re
import sys
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from pathlib import Path
import difflib

ROOT = Path(__file__).resolve().parents[2]
SETTINGS = ROOT / "mods" / "gameRevision_107829_settings" / "assets" / "29oct2012" / "gameSettings.xml"
GENERATED = ROOT / "build" / "generated"
OUT = ROOT / "build" / "visual-catalog"
ASSET_REF = re.compile(r"assets/([^\"\s<>]+?\.swf)/([^\"\s<>]+)")

PRECEDENCE = (
    "sol_assets_octdict",
    "sol_assets_old",
    "NEWER_",
    "SAME_",
    "OLDER_",
    "UNKNOWN_",
    "mods/",
)

BITMAP_TAGS = {6, 20, 21, 35, 36}
SPRITE_TAGS = {39}
SHAPE_TAGS = {2, 22, 32, 83}
MORPH_TAGS = {46, 84}
TEXT_TAGS = {10, 11, 33, 37, 48, 75, 91}


def source_rank(path: str) -> tuple[int, int, str]:
    for index, token in enumerate(PRECEDENCE):
        if token in path:
            return (index, len(path), path)
    return (len(PRECEDENCE), len(path), path)


def load_swf_files() -> dict[str, list[str]]:
    data = json.loads((GENERATED / "swf-index.json").read_text())
    files: dict[str, list[str]] = defaultdict(list)
    for record in data["files"]:
        files[Path(record["file"]).name].append(record["file"])
    for name in files:
        files[name].sort(key=source_rank)
    return files


def load_symbols() -> dict[str, list[dict]]:
    raw = json.loads((GENERATED / "symbols.json").read_text())
    by_file: dict[str, list[dict]] = defaultdict(list)
    for path, entries in raw.items():
        for entry in entries:
            by_file[Path(path).name].append({"path": path, "id": entry["id"], "name": entry["name"]})
    for name in by_file:
        by_file[name].sort(key=lambda entry: (source_rank(entry["path"]), entry["name"]))
    return by_file


def tag_kind(code: int) -> str:
    if code in BITMAP_TAGS:
        return "bitmap"
    if code in SPRITE_TAGS:
        return "sprite"
    if code in SHAPE_TAGS:
        return "shape"
    if code in MORPH_TAGS:
        return "morph"
    if code in TEXT_TAGS:
        return "text"
    return "other"


def load_tag_kinds(paths: set[str]) -> dict[str, dict[str, str]]:
    cache_path = OUT / "tag-kinds.json"
    cache = json.loads(cache_path.read_text()) if cache_path.exists() else {}
    sys.path.insert(0, str(ROOT / "tools" / "extract"))
    from swf import read_swf
    changed = False
    for path in sorted(paths):
        if path in cache:
            continue
        full = ROOT / path
        if not full.exists():
            cache[path] = {}
            changed = True
            continue
        try:
            swf = read_swf(full)
        except Exception:
            cache[path] = {}
            changed = True
            continue
        kinds: dict[str, str] = {}
        for tag in swf.walk():
            if tag.code in BITMAP_TAGS | SPRITE_TAGS | SHAPE_TAGS | MORPH_TAGS | TEXT_TAGS and len(tag.payload) >= 2:
                tag_id = int.from_bytes(tag.payload[:2], "little")
                kinds[str(tag_id)] = tag_kind(tag.code)
        cache[path] = kinds
        changed = True
    if changed:
        OUT.mkdir(parents=True, exist_ok=True)
        cache_path.write_text(json.dumps(cache, separators=(",", ":")))
    return cache


def category_of(item: ET.Element) -> str:
    kind = item.get("type") or ""
    subtype = item.get("subtype") or ""
    if kind == "Buildable":
        if item.find("unit") is not None or subtype in ("army", "air", "navy"):
            return "unit"
        if subtype == "decoration":
            return "decoration"
        if subtype in ("plant", "rock", "prop"):
            return "prop"
        return "buildable_other"
    if kind == "building":
        return "building"
    if kind == "Baddie":
        return "enemy"
    if kind == "villain":
        return "villain"
    if kind == "mercenary":
        return "mercenary"
    if kind == "npc":
        return "npc"
    if kind == "consumable":
        return "consumable"
    if kind in ("seed", "bundle", "speedup", "energizer", "lootable", "collectable", "Collecatble"):
        return "item"
    if kind in ("upgrade", "buildablepart", "mechpart"):
        return "component"
    if kind in ("IslandGroup", "expansion", "road", "Avatar", "VisitorAvatar", "unit", "pvpmarker", "Replay"):
        return "world"
    return "other"


def unit_branch(item: ET.Element) -> str | None:
    unit = item.find("unit")
    if unit is None:
        return None
    raw = (unit.get("type") or "") + "," + (item.get("subtype") or "") + "," + (item.get("unitClass") or "")
    tokens = {token.strip() for token in raw.split(",")}
    if "mega" in tokens or any(token.startswith("mega_") for token in tokens):
        return "mega"
    if "air" in tokens:
        return "air"
    if "sea" in tokens or "navy" in tokens:
        return "navy"
    if "land" in tokens or "army" in tokens:
        return "land"
    return "other"


def collect_references(item: ET.Element) -> list[dict]:
    found: dict[str, dict] = {}
    for element in item.iter():
        for key, value in element.attrib.items():
            for match in ASSET_REF.finditer(value or ""):
                url = f"assets/{match.group(1)}/{match.group(2)}"
                entry = found.setdefault(url, {"url": url, "fields": [], "swf": Path(match.group(1)).name, "symbol": match.group(2)})
                field = f"{element.tag}/@{key}"
                if field not in entry["fields"]:
                    entry["fields"].append(field)
        if element.text:
            for match in ASSET_REF.finditer(element.text):
                url = f"assets/{match.group(1)}/{match.group(2)}"
                entry = found.setdefault(url, {"url": url, "fields": [], "swf": Path(match.group(1)).name, "symbol": match.group(2)})
                field = f"{element.tag}/text"
                if field not in entry["fields"]:
                    entry["fields"].append(field)
    return list(found.values())


class Resolver:
    def __init__(self, files: dict[str, list[str]], symbols: dict[str, list[dict]]):
        self.files = files
        self.symbols = symbols
        self.canonical: dict[str, str | None] = {}
        self.by_name: dict[str, list[dict]] = defaultdict(list)
        for name, paths in files.items():
            self.canonical[name] = paths[0] if paths else None
        for swf_name, entries in symbols.items():
            path = self.canonical.get(swf_name)
            for entry in entries:
                self.by_name[entry["name"]].append({"swf": swf_name, "path": path, "tag_id": entry["id"]})

    def resolve(self, swf: str, symbol: str) -> dict:
        path = self.canonical.get(swf)
        if path is None:
            close = difflib.get_close_matches(swf, list(self.files.keys()), n=3, cutoff=0.85)
            return {"status": "missing_swf", "candidates": close}
        entries = self.symbols.get(swf, [])
        exact = next((entry for entry in entries if entry["name"] == symbol), None)
        if exact is not None:
            return {"status": "present", "swf_path": path, "tag_id": exact["id"]}
        insensitive = next((entry for entry in entries if entry["name"].lower() == symbol.lower()), None)
        if insensitive is not None:
            return {"status": "alias", "swf_path": path, "tag_id": insensitive["id"], "candidate": insensitive["name"]}
        base = re.split(r"[.:]", symbol)[0]
        alias = next((entry for entry in entries if re.split(r"[.:]", entry["name"])[0] == base), None)
        if alias is not None:
            return {"status": "alias", "swf_path": path, "tag_id": alias["id"], "candidate": alias["name"]}
        close = difflib.get_close_matches(symbol, [entry["name"] for entry in entries], n=3, cutoff=0.9)
        if close:
            entry = next(entry for entry in entries if entry["name"] == close[0])
            return {"status": "alias_candidate", "swf_path": path, "tag_id": entry["id"], "candidate": entry["name"]}
        elsewhere = [
            candidate for candidate in self.by_name.get(symbol, [])
            if candidate["swf"] != swf
        ]
        if elsewhere:
            return {"status": "missing_symbol", "swf_path": path, "cross_swf": elsewhere[:5]}
        return {"status": "missing_symbol", "swf_path": path}


def main() -> int:
    root = ET.parse(SETTINGS).getroot()
    files = load_swf_files()
    symbols = load_symbols()
    resolver = Resolver(files, symbols)
    items = list(root.find("items"))
    collected = []
    for item in items:
        refs = collect_references(item)
        for ref in refs:
            ref.update(resolver.resolve(ref["swf"], ref["symbol"]))
        linked = sorted({node.get("item") for node in item.iter("baddie") if node.get("item")})
        collected.append({
            "name": item.get("name"),
            "code": item.get("code"),
            "type": item.get("type"),
            "subtype": item.get("subtype"),
            "unit_class": item.get("unitClass"),
            "unit_type": item.find("unit").get("type") if item.find("unit") is not None else None,
            "unit_branch": unit_branch(item),
            "category": category_of(item),
            "linked_items": linked,
            "references": refs,
        })
    resolved_paths = {ref["swf_path"] for item in collected for ref in item["references"] if ref.get("swf_path")}
    tag_kinds = load_tag_kinds(resolved_paths)
    by_name = {item["name"]: item for item in collected if item["name"]}
    by_code = {item["code"]: item for item in collected if item["code"]}
    for item in collected:
        for ref in item["references"]:
            path = ref.get("swf_path")
            if path and ref.get("tag_id") is not None:
                ref["tag_kind"] = tag_kinds.get(path, {}).get(str(ref["tag_id"]), "unknown")
            else:
                ref["tag_kind"] = None
        links = []
        for name in item["linked_items"]:
            target = by_name.get(name) or by_code.get(name)
            if target is None:
                status = "missing_item"
            elif not target["references"]:
                status = "no_visual_refs"
            elif any(ref["status"] in ("present", "alias") for ref in target["references"]):
                status = "resolved"
            else:
                status = "unresolved"
            links.append({
                "id": name,
                "name": target["name"] if target else None,
                "status": status,
                "category": target["category"] if target else None,
            })
        item["linked_status"] = links
    refs = [ref for item in collected for ref in item["references"]]
    status_counts = Counter(ref["status"] for ref in refs)
    kind_counts = Counter(ref.get("tag_kind") or "unresolved" for ref in refs)
    category_stats: dict[str, dict] = {}
    for item in collected:
        stat = category_stats.setdefault(item["category"], {
            "items": 0, "items_with_refs": 0, "items_resolved": 0, "items_resolved_or_linked": 0,
            "refs": 0, "missing_swf": 0, "missing_symbol": 0, "alias": 0,
            "bitmap": 0, "sprite": 0, "shape": 0, "morph": 0, "text": 0, "unknown": 0,
        })
        stat["items"] += 1
        if item["references"]:
            stat["items_with_refs"] += 1
        direct = any(ref["status"] in ("present", "alias") for ref in item["references"])
        if direct:
            stat["items_resolved"] += 1
        if direct or any(link["status"] == "resolved" for link in item["linked_status"]):
            stat["items_resolved_or_linked"] += 1
        for ref in item["references"]:
            stat["refs"] += 1
            stat[ref["status"]] = stat.get(ref["status"], 0) + 1
            kind = ref.get("tag_kind") or "unknown"
            stat[kind] = stat.get(kind, 0) + 1
    units = [item for item in collected if item["category"] == "unit"]
    unit_branches = Counter(item["unit_branch"] or "none" for item in units)
    catalog = {
        "revision": "107829",
        "source": SETTINGS.relative_to(ROOT).as_posix(),
        "totals": {
            "items": len(collected),
            "items_with_refs": sum(1 for item in collected if item["references"]),
            "references": len(refs),
            "unique_references": len({ref["url"] for ref in refs}),
            "status": dict(sorted(status_counts.items())),
            "tag_kind": dict(sorted(kind_counts.items())),
            "units": len(units),
            "unit_branches": dict(sorted(unit_branches.items())),
            "items_resolved": sum(stat["items_resolved"] for stat in category_stats.values()),
            "items_resolved_or_linked": sum(stat["items_resolved_or_linked"] for stat in category_stats.values()),
        },
        "categories": dict(sorted(category_stats.items())),
        "items": collected,
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "catalog.json").write_text(json.dumps(catalog, indent=1))
    unresolved = [
        {"item": item["name"], "code": item["code"], "category": item["category"], **ref}
        for item in collected for ref in item["references"]
        if ref["status"] not in ("present", "alias")
    ]
    (OUT / "unresolved.json").write_text(json.dumps({
        "revision": "107829",
        "totals": dict(sorted(Counter(ref["status"] for ref in unresolved).items())),
        "references": unresolved,
    }, indent=1))
    (OUT / "coverage.json").write_text(json.dumps({
        "revision": "107829",
        "totals": catalog["totals"],
        "categories": catalog["categories"],
    }, indent=1))
    print(json.dumps(catalog["totals"], indent=1))
    for name, stat in sorted(category_stats.items()):
        print(f"{name}: items={stat['items']} con_refs={stat['items_with_refs']} resueltos={stat['items_resolved']} resueltos_o_vinculados={stat['items_resolved_or_linked']} refs={stat['refs']} bitmap={stat.get('bitmap', 0)} sprite={stat.get('sprite', 0)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
