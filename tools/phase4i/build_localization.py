#!/usr/bin/env python3
import argparse
import json
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def referenced_keys(tutorial, missions):
    keys = set()
    for step in tutorial:
        if step["text"]:
            keys.add(step["text"])
    for mission in missions:
        for field in ("title", "description", "hint", "complete"):
            if mission.get(field):
                keys.add(mission[field])
        for task in mission["tasks"]:
            if task.get("description"):
                keys.add(task["description"])
    return keys


def main():
    parser = argparse.ArgumentParser(description="Extrae solo las cadenas de en_US.xml usadas por tutorial y misiones")
    parser.add_argument("--strings", default="mods/gameRevision_107829_settings/assets/29oct2012/en_US.xml")
    parser.add_argument("--tutorial", default="android-native/app/src/main/assets/game-data/tutorial.json")
    parser.add_argument("--missions", default="android-native/app/src/main/assets/game-data/missions.json")
    parser.add_argument("--output", default="android-native/app/src/main/assets/game-data/localization.json")
    args = parser.parse_args()

    tutorial = json.loads((ROOT / args.tutorial).read_text(encoding="utf-8"))
    missions = json.loads((ROOT / args.missions).read_text(encoding="utf-8"))
    keys = referenced_keys(tutorial, missions)

    root = ET.parse(ROOT / args.strings).getroot()
    packaged = {}
    plain = {}
    for package in root.findall("pkg"):
        package_name = package.get("name") or ""
        for string in package.findall("string"):
            key = string.get("key") or ""
            value = string.findtext("original") or ""
            packaged[f"{package_name}:{key}"] = value
            plain.setdefault(key, value)

    resolved = {}
    for reference in sorted(keys):
        value = packaged.get(reference) or plain.get(reference)
        resolved[reference] = {"text": value if value is not None else reference, "resolved": value is not None}
    (ROOT / args.output).write_text(json.dumps(resolved, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    found = sum(1 for entry in resolved.values() if entry["resolved"])
    print(json.dumps({"referenced": len(keys), "resolved": found, "unresolved": len(keys) - found}))


if __name__ == "__main__":
    main()
