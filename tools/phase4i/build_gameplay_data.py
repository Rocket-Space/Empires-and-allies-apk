#!/usr/bin/env python3
import argparse
import collections
import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DURATION = re.compile(r"(\d+(?:\.\d+)?)([smhd])")
RESOURCES = {"coins", "oil", "wood", "aluminum", "copper", "gold", "iron", "uranium", "energy"}


def to_int(value, default=0):
    try:
        return int(float(value))
    except (TypeError, ValueError):
        return default


def duration_ms(text):
    if not text:
        return None
    match = DURATION.fullmatch(text.strip())
    if not match:
        return None
    value = float(match.group(1))
    unit = match.group(2)
    factor = {"s": 1000, "m": 60_000, "h": 3_600_000, "d": 86_400_000}[unit]
    return int(value * factor)


def cost_of(element):
    cost = []
    other = {}
    if element is None:
        return cost, other
    for key, value in element.attrib.items():
        try:
            number = int(float(value))
        except ValueError:
            continue
        if key in RESOURCES:
            cost.append({"resource": key, "value": number})
        else:
            other[key] = number
    return cost, other


def defines_of(item):
    result = {}
    for define in item.iter("define"):
        name = define.get("name")
        if name:
            result[name] = define.get("value")
    return result


def primary_image(item):
    images = item.findall("image")
    for preferred in ("sw", "Active", "Placing", "icon"):
        for image in images:
            if image.get("name") == preferred and image.get("url"):
                return image.get("url")
    for image in images:
        if image.get("url"):
            return image.get("url")
    return None


def store_image(item):
    if item.get("type") in ("building", "Buildable"):
        return primary_image(item)
    images = item.findall("image")
    for preferred in ("icon", "sw", "Active", "Placing"):
        for image in images:
            url = image.get("url")
            if image.get("name") == preferred and url and ".swf/" in url:
                return url
    for image in images:
        url = image.get("url")
        if url and ".swf/" in url:
            return url
    return None


def build(items, wanted=None, wanted_types=frozenset()):
    menu_names = {}
    locale_path = ROOT / "assets/32995/en_US.xml"
    if locale_path.is_file():
        for string in ET.parse(locale_path).getroot().iter("string"):
            original = string.find("original")
            if original is not None and original.text:
                menu_names[string.get("key")] = original.text.strip()
    buildings = []
    seen = set()
    for item in items:
        if item.get("type") == "buildmenuproxy":
            continue
        if wanted is not None and item.get("type") != "building" and item.get("type") not in wanted_types and (item.get("type"), item.get("subtype")) not in wanted:
            continue
        if item.get("name") in seen:
            continue
        seen.add(item.get("name"))
        values = defines_of(item)
        cost, other = cost_of(item.find("cost"))
        maturing = duration_ms(values.get("$MaturingDuration"))
        coins = values.get("$CollectingTaxesCoins")
        production = None
        production_status = "UNRECOVERED"
        if item.get("type") == "building" and coins and maturing:
            try:
                amount = int(coins)
            except ValueError:
                amount = 0
            if amount > 0:
                production = {"resource": "coins", "amount": amount, "interval_ms": maturing, "capacity": amount * 10}
                production_status = "HISTORICAL"
        build_ms = maturing if production is None and maturing else None
        buildings.append({
            "id": item.get("name"),
            "name": item.get("name"),
            "display_name": menu_names.get(f"{item.get('name')}_menuName") or (item.get("name") or "").replace("_", " "),
            "code": item.get("code") or "",
            "subtype": item.get("subtype") or "",
            "width": to_int(item.findtext("sizeX"), 1),
            "height": to_int(item.findtext("sizeY"), 1),
            "cost": cost,
            "other_cost": other,
            "build_ms": build_ms if build_ms is not None else 60_000,
            "build_ms_status": "HISTORICAL" if build_ms is not None else "PROVISIONAL",
            "production": production,
            "production_status": production_status,
            "required_level": to_int(item.findtext("requiredLevel"), 1),
            "required_workers": to_int(item.findtext("requiredWorkers"), 0),
            "clear_steps": to_int(values.get("$ClearSteps"), 1),
            "build_steps": to_int(values.get("$BuildSteps"), 1),
            "final_steps": to_int(values.get("$FinalSteps"), 1),
            "produces_wood": to_int(values.get("$ProducesWood"), 0),
            "produces_oil": to_int(values.get("$ProducesOil"), 0),
            "produces_food": to_int(values.get("$ProducesFood"), 0),
            "produces_rare": to_int(values.get("$ProducesRare"), 0),
            "produces_xp": to_int(values.get("$ProducesXp"), 0),
            "store_type": item.get("type") or "",
            "image": store_image(item),
        })
    return buildings


def build_units(items):
    menu_names = {}
    locale_path = ROOT / "assets/32995/en_US.xml"
    if locale_path.is_file():
        for string in ET.parse(locale_path).getroot().iter("string"):
            original = string.find("original")
            if original is not None and original.text:
                menu_names[string.get("key")] = original.text.strip()
    units = {}
    duplicates = 0
    for item in items:
        if item.get("type") != "Buildable" or item.get("subtype") not in ("army", "air", "navy", "plant"):
            continue
        name = item.get("name")
        if name in units:
            duplicates += 1
            continue
        values = defines_of(item)
        reference = item.find("referenceValues")
        train_ms = duration_ms(values.get("$MaturingDuration"))
        cost, other = cost_of(item.find("cost"))
        unit_info = item.find("unit")
        units[name] = {
            "id": name,
            "display_name": menu_names.get(f"{name}_menuName") or name.replace("_", " "),
            "code": item.get("code") or "",
            "kind": item.get("subtype"),
            "unit_type": unit_info.get("type") if unit_info is not None else "",
            "strength": to_int(unit_info.get("strength")) if unit_info is not None else 0,
            "energy": to_int(unit_info.get("energy")) if unit_info is not None else 0,
            "tier": to_int(unit_info.get("tier")) if unit_info is not None else 0,
            "cost": cost,
            "other_cost": other,
            "required_level": to_int(item.findtext("requiredLevel"), 1),
            "train_ms": train_ms if train_ms is not None else 30_000,
            "train_ms_status": "HISTORICAL" if train_ms is not None else "PROVISIONAL",
            "trainer": reference.get("referenceName") if reference is not None else None,
            "image": primary_image(item),
        }
    return sorted(units.values(), key=lambda entry: entry["id"]), duplicates


def build_missions(path):
    root = ET.parse(path).getroot()
    missions = []
    for quest in root.findall("quest"):
        tasks = []
        for position, task in enumerate(quest.findall("./tasks/task")):
            attributes = dict(task.attrib)
            action = attributes.pop("action", "")
            total = to_int(attributes.pop("total", "1"), 1)
            description = attributes.pop("desc", "")
            icon = attributes.pop("icon", "")
            attributes.pop("sticky", None)
            tasks.append({
                "id": f"{quest.get('name')}:{position}",
                "action": action,
                "required": total,
                "description": description,
                "icon": icon,
                "targets": attributes,
            })
        rewards = []
        for reward in quest.findall("./reward"):
            rewards.append({
                "kind": reward.get("type") or "",
                "count": to_int(reward.get("count")),
                "item": reward.get("item") or "",
            })
        requirements = []
        for require in quest.findall("./requires"):
            requirements.append({
                "kind": require.get("type") or "",
                "count": to_int(require.get("count")),
                "quest_tree": require.get("questTree") or "",
            })
        sequels = [sequel.get("name") for sequel in quest.findall("./sequels/sequel")]
        missions.append({
            "id": quest.get("name"),
            "title": quest.get("title") or "",
            "description": quest.get("desc") or "",
            "hint": quest.get("hint") or "",
            "complete": quest.get("complete") or "",
            "visible": quest.get("visible") == "true",
            "forced": quest.get("forced") == "true",
            "intro_icon": quest.get("introIcon") or "",
            "requirements": requirements,
            "sequels": sequels,
            "tasks": tasks,
            "rewards": rewards,
        })
    return missions


def build_tutorial(path):
    root = ET.parse(path).getroot()
    tutorial = root.find("tutorial")
    steps = []
    if tutorial is None:
        return steps
    for step in tutorial.findall("step"):
        steps.append({
            "id": step.get("id") or "",
            "text": step.get("text") or "",
            "validate_placement": step.get("validatePlacement") or None,
            "combat_step": step.get("combatStep") == "true",
            "funcs": [{"name": func.get("name") or "", "param": func.get("param") or ""} for func in step.findall("func")],
        })
    return steps


def main():
    parser = argparse.ArgumentParser(description="Genera los datos jugables de Fase 4I desde los XML historicos")
    parser.add_argument("--settings", default="mods/gameRevision_107829_settings/assets/29oct2012/gameSettings.xml")
    parser.add_argument("--quests", default="mods/gameRevision_107829_settings/assets/29oct2012/questSettings.xml")
    parser.add_argument("--previous-buildings", default=None)
    parser.add_argument("--output", default="android-native/app/src/main/assets/game-data")
    parser.add_argument("--report", default="recovery/phase4i/data/GAMEPLAY_DATA_REPORT.md")
    args = parser.parse_args()

    settings = ET.parse(ROOT / args.settings).getroot()
    items = list(settings.find("items"))
    build_categories_element = settings.find("buildCategories")
    wanted = set()
    if build_categories_element is not None:
        for category in build_categories_element:
            for entry in category.findall("./types/type"):
                if entry.get("name") == "buildmenuproxy":
                    continue
                for subtype in (entry.get("subtypes") or "").split(";"):
                    if subtype:
                        wanted.add((entry.get("name"), subtype))
    wanted_types = set()
    inventory_for_wanted = settings.find("inventoryCategories")
    if inventory_for_wanted is not None:
        for category in inventory_for_wanted:
            for entry in category.findall("./types/type"):
                subtypes = [subtype for subtype in (entry.get("subtypes") or "").split(";") if subtype]
                if subtypes:
                    for subtype in subtypes:
                        wanted.add((entry.get("name"), subtype))
                else:
                    wanted_types.add(entry.get("name"))
    wanted.add(("Buildable", "prop"))
    buildings = build(items, wanted, wanted_types)
    if args.previous_buildings and Path(args.previous_buildings).exists():
        previous = json.loads(Path(args.previous_buildings).read_text(encoding="utf-8"))
        current = {entry["id"]: entry for entry in buildings}
        previous_ids = {entry["id"] for entry in previous}
        buildings = [current.get(entry["id"], entry) for entry in previous] + [entry for entry in buildings if entry["id"] not in previous_ids]
    units, unit_duplicates = build_units(items)
    trainers = collections.defaultdict(list)
    for unit in units:
        if unit["trainer"]:
            trainers[unit["trainer"]].append({
                "unit_id": unit["id"],
                "cost": unit["cost"],
                "train_ms": unit["train_ms"],
            })
    for building in buildings:
        building["trains"] = trainers.get(building["name"], [])
        if not building.get("upgrades") and building.get("store_type") not in ("building",) and building.get("subtype") not in ("decoration", "road"):
            building["upgrades"] = []
            building["upgrade_status"] = "PROVISIONAL"
        elif not building.get("upgrades"):
            upgrades = []
            for level in range(2, 6):
                multiplier = level - 1
                cost = [
                    {"resource": entry["resource"], "value": entry["value"] * multiplier}
                    for entry in building.get("cost", [])
                    if entry["value"] > 0
                ]
                if not cost:
                    cost = [{"resource": "coins", "value": 100 * multiplier}]
                upgrades.append({"level": level, "cost": cost, "upgrade_ms": 30_000 * multiplier})
            building["upgrades"] = upgrades
            building["upgrade_status"] = "PROVISIONAL"
        else:
            building["upgrade_status"] = "HISTORICAL"
    missions = build_missions(ROOT / args.quests)
    tutorial = build_tutorial(ROOT / args.settings)
    categories = []
    if build_categories_element is not None:
        catalog_ids = {building["id"] for building in buildings}
        by_id = {building["id"]: building for building in buildings}
        xml_index = {item.get("name"): index for index, item in enumerate(items)}
        dated = {item.get("name"): item.find("requiredDate") is not None for item in items}

        def order_key(item_id, category_id):
            entry = by_id.get(item_id, {})
            head = (1 if dated.get(item_id) else 0,)
            if category_id == "power-ups":
                return head + (entry.get("required_level") or 1, xml_index.get(item_id, 999999))
            return head + (xml_index.get(item_id, 999999),)

        for category in build_categories_element:
            subtypes = set()
            ids = []
            for entry in category.findall("./types/type"):
                if entry.get("name") == "buildmenuproxy":
                    continue
                subs = [subtype for subtype in (entry.get("subtypes") or "").split(";") if subtype]
                subtypes.update(subs)
                for item in items:
                    if item.get("type") == entry.get("name") and item.get("subtype") in subs and item.get("name") in catalog_ids and item.get("name") not in ids:
                        ids.append(item.get("name"))
            category_id = (category.get("label") or "Otros").lower().replace(" ", "_").replace("!", "")
            ids.sort(key=lambda item_id: order_key(item_id, category_id))
            if ids:
                label = category.get("label") or "Otros"
                icon_url = category.get("icon") or ""
                categories.append({
                    "id": label.lower().replace(" ", "_").replace("!", ""),
                    "label": label,
                    "display_key": category.get("displayKey") or "",
                    "icon": icon_url.split(".swf/")[-1] if ".swf/" in icon_url else None,
                    "subtypes": sorted(subtypes),
                    "buildings": ids,
                })
    inventory_categories = []
    inventory_element = settings.find("inventoryCategories")
    if inventory_element is not None:
        for category in inventory_element:
            types = [
                {
                    "name": entry.get("name") or "",
                    "subtypes": [subtype for subtype in (entry.get("subtypes") or "").split(";") if subtype],
                    "unit_types": entry.get("unitTypes") or "",
                    "ignore_unit_types": entry.get("ignoreUnitTypes") or "",
                }
                for entry in category.findall("./types/type")
            ]
            label = category.get("label") or "Otros"
            icon_url = category.get("icon") or ""
            inventory_categories.append({
                "id": label.lower().replace(" ", "_").replace("!", ""),
                "label": label,
                "display_key": category.get("displayKey") or "",
                "icon": icon_url.split(".swf/")[-1] if ".swf/" in icon_url else None,
                "types": types,
            })
    levels = [
        {"level": int(element.get("num") or 1), "required_xp": int(element.get("requiredXP") or 0)}
        for element in settings.findall("./levels/level")
    ]

    output = ROOT / args.output
    output.mkdir(parents=True, exist_ok=True)
    documents = {
        "buildings.json": buildings,
        "units.json": units,
        "missions.json": missions,
        "tutorial.json": tutorial,
        "levels.json": levels,
        "build_categories.json": categories,
        "inventory_categories.json": inventory_categories,
    }
    for name, value in documents.items():
        (output / name).write_text(json.dumps(value, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")

    action_counts = collections.Counter(task["action"] for mission in missions for task in mission["tasks"])
    report = {
        "sources": {"settings": args.settings, "quests": args.quests},
        "buildings": {
            "total": len(buildings),
            "historical_build_time": sum(1 for entry in buildings if entry.get("build_ms_status") == "HISTORICAL"),
            "provisional_build_time": sum(1 for entry in buildings if entry.get("build_ms_status") == "PROVISIONAL"),
            "historical_production": sum(1 for entry in buildings if entry.get("production_status") == "HISTORICAL"),
            "unrecovered_production": sum(1 for entry in buildings if entry.get("production_status") == "UNRECOVERED"),
        },
        "units": {
            "total": len(units),
            "duplicates": unit_duplicates,
            "historical_train_time": sum(1 for entry in units if entry["train_ms_status"] == "HISTORICAL"),
            "provisional_train_time": sum(1 for entry in units if entry["train_ms_status"] == "PROVISIONAL"),
            "with_trainer": sum(1 for entry in units if entry["trainer"]),
        },
        "missions": {
            "total": len(missions),
            "tasks": sum(len(mission["tasks"]) for mission in missions),
            "task_actions": dict(action_counts.most_common()),
        },
        "tutorial": {"steps": len(tutorial)},
        "levels": {"count": len(levels), "max_level": max((entry["level"] for entry in levels), default=1)},
    }
    report_path = ROOT / args.report
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text("# Fase 4I - Datos jugables\n\n" + json.dumps(report, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(report))


if __name__ == "__main__":
    main()
