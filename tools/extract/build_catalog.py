from __future__ import annotations

import json
import re
import sys
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "build" / "generated"
SETTINGS = ROOT / "mods" / "gameRevision_107829_settings" / "assets" / "29oct2012"
ASSET_REF = re.compile(r"assets/([^\"\s<>]+?\.swf)/([^\"\s<>]+)")

SOURCES = {
    "gameSettings": SETTINGS / "gameSettings.xml",
    "questSettings": SETTINGS / "questSettings.xml",
    "en_US": SETTINGS / "en_US.xml",
}

MVP_ITEM_HINT = re.compile(r"(tutorial|Hud\.swf|GeneralAssetGroup_UI|quest_bar|CombatBar|FriendBar|PlayerStats|SettingsMenu|OptionMenu)", re.I)
EXPANSION_HINT = re.compile(r"(Episode0[1-5]|Campaign0[1-2]|Miniseries0[0-5])", re.I)
ADVANCED_HINT = re.compile(r"(Seasons_|MegaSeries_|Units_Moon|_T8_|Episode1[0-7])", re.I)
SECONDARY_HINT = re.compile(r"(MOTD|promo|Promo|Raffle|BlackMarket|TreasureVault|SlotMachine|Casino|Viral|WorldGames|Gift)", re.I)


def stem(name: str) -> str:
    return re.split(r"[.:]", name)[0]


def load_symbols():
    raw = json.loads((OUT / "symbols.json").read_text())
    exact: set[tuple[str, str]] = set()
    by_stem: dict[tuple[str, str], set[str]] = defaultdict(set)
    files: set[str] = set()
    for path, entries in raw.items():
        base = Path(path).name
        files.add(base)
        for entry in entries:
            name = entry["name"]
            exact.add((base, name))
            by_stem[(base, stem(name))].add(name)
    return exact, by_stem, files


def item_index():
    root = ET.parse(SOURCES["gameSettings"]).getroot()
    items = {}
    for item in root.find("items"):
        name = item.get("name")
        if not name:
            continue
        images = [img.get("url") for img in item.findall("image") if img.get("url")]
        items[name] = {
            "type": item.get("type"),
            "subtype": item.get("subtype"),
            "code": item.get("code"),
            "size": (item.findtext("sizeX"), item.findtext("sizeY"), item.findtext("sizeZ")),
            "cost": dict(item.find("cost").attrib) if item.find("cost") is not None else {},
            "state_machine": (item.find("stateMachineValues").get("stateMachineName") if item.find("stateMachineValues") is not None else None),
            "images": images,
        }
    return items


def initial_items():
    data = json.loads((ROOT / "allies" / "initial-island.json").read_text())
    return {obj["itemName"] for obj in data["objects"]}


def priority_for(swf_name: str, ref: str, mvp_images: set[str]) -> str:
    full = f"{swf_name}/{ref}"
    if full in mvp_images:
        return "mvp"
    if MVP_ITEM_HINT.search(full):
        return "mvp"
    if SECONDARY_HINT.search(full):
        return "secondary"
    if ADVANCED_HINT.search(full):
        return "advanced"
    if EXPANSION_HINT.search(full):
        return "expansion"
    return "unknown"


def main() -> int:
    exact, by_stem, files = load_symbols()
    items = item_index()
    island = initial_items()
    mvp_images = set()
    for name in island:
        for url in items.get(name, {}).get("images", []):
            match = ASSET_REF.search(url)
            if match:
                mvp_images.add(f"{Path(match.group(1)).name}/{match.group(2)}")
    refs: dict[tuple[str, str], dict] = {}
    for source, path in SOURCES.items():
        text = path.read_text(encoding="utf-8", errors="replace")
        for swf, symbol in ASSET_REF.findall(text):
            key = (Path(swf).name, symbol)
            entry = refs.setdefault(
                key,
                {"swf": key[0], "symbol": key[1], "occurrences": 0, "sources": Counter(), "priority": "unknown"},
            )
            entry["occurrences"] += 1
            entry["sources"][source] += 1
    for key, entry in refs.items():
        if key in exact:
            entry["status"] = "present"
        elif (key[0], stem(key[1])) in by_stem:
            entry["status"] = "present_stem"
            entry["candidates"] = sorted(by_stem[(key[0], stem(key[1]))])
        elif key[0] not in files:
            entry["status"] = "missing_swf"
        else:
            entry["status"] = "missing_symbol"
        entry["priority"] = priority_for(key[0], key[1], mvp_images)
        entry["sources"] = dict(entry["sources"])
    catalog = {
        "revision": "107829",
        "initial_island_items": sorted(island),
        "mvp_image_refs": sorted(mvp_images),
        "items": {name: items[name] for name in sorted(island) if name in items},
        "references": sorted(refs.values(), key=lambda e: (e["swf"], e["symbol"])),
    }
    (OUT / "catalog.json").write_text(json.dumps(catalog, indent=1))
    by_status = Counter(e["status"] for e in refs.values())
    by_priority = Counter(e["priority"] for e in refs.values())
    mvp = [e for e in refs.values() if e["priority"] == "mvp"]
    mvp_missing = [e for e in mvp if e["status"].startswith("missing")]
    print(f"Referencias únicas: {len(refs)}")
    print(f"Estados: {dict(sorted(by_status.items()))}")
    print(f"Prioridades: {dict(sorted(by_priority.items()))}")
    print(f"MVP: {len(mvp)} referencias, {len(mvp_missing)} ausentes")
    print(f"Items de la isla inicial: {len(island)}")
    print(f"Imágenes MVP distintas: {len(mvp_images)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
