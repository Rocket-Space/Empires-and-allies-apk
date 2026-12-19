from __future__ import annotations

import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SETTINGS = ROOT / "mods" / "gameRevision_107829_settings" / "assets" / "29oct2012"
TARGET = ROOT / "android-native" / "app" / "src" / "main" / "assets" / "game-data"
RESOURCES = ["coins", "oil", "wood", "aluminum", "copper", "gold", "iron", "uranium", "energy"]
ASSET_REF = re.compile(r"assets/[^\"\s<>]+?\.swf/([^\"\s<>]+)")


def parse_duration(value: str | None) -> int | None:
    if not value:
        return None
    raw = value.split(":")[-1].strip()
    match = re.match(r"^([\d.]+)(ms|s|m|h|d)?$", raw)
    if not match:
        return None
    amount = float(match.group(1))
    unit = match.group(2) or "s"
    factor = {"ms": 1, "s": 1000, "m": 60000, "h": 3600000, "d": 86400000}[unit]
    return int(amount * factor)


def parse_number(value: str | None) -> int | None:
    if not value:
        return None
    raw = value.split(":")[-1].strip()
    try:
        return int(float(raw))
    except ValueError:
        return None


def production_for(node: ET.Element) -> dict | None:
    duration = None
    for state in node:
        if state.get("label") in ("maturing", "growing", "working"):
            duration = parse_duration(state.get("duration"))
            if duration:
                break
    if not duration:
        return None
    for state in node:
        if state.get("label") in ("spawning", "harvesting"):
            for resource in RESOURCES:
                amount = parse_number(state.get(resource))
                if amount and amount > 0:
                    return {"resource": resource, "amount": amount, "interval_ms": duration}
    return None


def main() -> int:
    root = ET.parse(SETTINGS / "gameSettings.xml").getroot()
    machines = {node.get("name"): node for node in root.find("stateMachines")}
    items = {}
    for item in root.find("items"):
        name = item.get("name")
        if not name:
            continue
        images = [img for img in item.findall("image") if img.get("url")]
        cost = item.find("cost")
        state_values = item.find("stateMachineValues")
        machine_name = state_values.get("stateMachineName") if state_values is not None else None
        items[name] = {
            "id": name,
            "name": name,
            "type": item.get("type"),
            "subtype": item.get("subtype"),
            "code": item.get("code"),
            "width": int(item.findtext("sizeX") or 1),
            "height": int(item.findtext("sizeY") or 1),
            "z": float(item.findtext("sizeZ") or 0),
            "placeable": item.get("placeable") == "true",
            "cost": {k: int(v) for k, v in (cost.attrib.items() if cost is not None else []) if k in RESOURCES},
            "state_machine": machine_name,
            "images": [
                {
                    "name": img.get("name"),
                    "url": img.get("url"),
                    "offset": img.get("offset", "0,0"),
                    "skew": img.get("skew"),
                    "animations": [
                        {"name": anim.get("name"), "anchor": anim.get("anchorPoint")}
                        for anim in img.findall("animation")
                    ],
                }
                for img in images
            ],
            "additional_images": [
                {
                    "name": img.get("name"),
                    "url": img.get("url"),
                    "offset": img.get("offset", "0,0"),
                    "skew": img.get("skew"),
                    "add_rare": img.get("addRare") == "true",
                }
                for img in item.findall("additionalImage")
            ],
        }
    island = json.loads((ROOT / "allies" / "initial-island.json").read_text())
    island_names = sorted({obj["itemName"] for obj in island["objects"]})
    island_items = []
    buildings = []
    for name, item in items.items():
        production = production_for(machines[item["state_machine"]]) if item["state_machine"] in machines else None
        entry = {
            "id": item["id"],
            "name": item["name"],
            "width": item["width"],
            "height": item["height"],
            "cost": [{"resource": key, "value": value} for key, value in item["cost"].items()],
            "build_ms": 0,
            "production": production,
        }
        if item["placeable"]:
            buildings.append(entry)
        if name in island_names:
            world_image = next((img for img in item["images"] if img["name"] in ("sw", "b3_n")), None)
            if world_image is None and item["images"]:
                world_image = item["images"][0]
            symbol = None
            if world_image:
                match = ASSET_REF.search(world_image["url"])
                symbol = match.group(1) if match else None
            island_items.append({
                "id": item["id"],
                "name": item["name"],
                "width": item["width"],
                "height": item["height"],
                "z": item["z"],
                "symbol": symbol,
                "offset": world_image["offset"] if world_image else "0,0",
                "images": item["images"],
                "additional_images": item["additional_images"],
                "type": item["type"],
                "subtype": item["subtype"],
            })
    resources = {}
    for node in root.find("resources"):
        kind = node.get("type")
        if kind in RESOURCES:
            resources[kind] = int(float(node.get("startingAmount", "0")))
    TARGET.mkdir(parents=True, exist_ok=True)
    (TARGET / "buildings.json").write_text(json.dumps(buildings, indent=0))
    (TARGET / "island-items.json").write_text(json.dumps(island_items, indent=0))
    (TARGET / "resources.json").write_text(json.dumps(resources, indent=0))
    producing = [b for b in buildings if b["production"]]
    print(f"edificios: {len(buildings)}")
    print(f"con producción recuperada: {len(producing)}")
    print(f"items de isla inicial: {len(island_items)}")
    print(f"recursos iniciales: {resources}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
