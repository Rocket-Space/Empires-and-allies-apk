#!/usr/bin/env python3
import argparse
import datetime
import hashlib
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "extract"))

from extract_assets import png_rgba  # noqa: E402

COLORS = {
    "unit": (52, 120, 190, 220),
    "building": (60, 150, 90, 220),
    "weapon": (190, 70, 60, 220),
    "fx": (230, 140, 40, 220),
    "terrain": (130, 100, 60, 220),
    "decoration": (150, 80, 170, 220),
    "ui": (40, 160, 180, 220),
    "sound": (220, 190, 50, 220),
    "font": (150, 150, 150, 220),
    "unknown": (190, 60, 160, 220),
}


def placeholder(category, path):
    color = COLORS.get(category, COLORS["unknown"])
    size = 64
    pixels = bytearray()
    for y in range(size):
        for x in range(size):
            distance = abs(x - size // 2) + abs(y - size // 2)
            if distance <= 26:
                pixels.extend(color)
            elif distance <= 30:
                pixels.extend((20, 20, 20, 230))
            else:
                pixels.extend((0, 0, 0, 0))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(png_rgba(size, size, bytes(pixels)))


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def local_libraries():
    found = set()
    for base in ("assets", "mods"):
        for dirpath, _, names in os.walk(ROOT / base):
            for name in names:
                if name.lower().endswith(".swf"):
                    found.add(name)
    return found


def main():
    parser = argparse.ArgumentParser(description="Genera el manifiesto central de recursos y los placeholders")
    parser.add_argument("--buildings", default="android-native/app/src/main/assets/game-data/buildings.json")
    parser.add_argument("--priorities", default="recovery/phase4h/catalog/library_priorities.json")
    parser.add_argument("--extracted", default="android-native/app/src/main/assets/extracted/manifest.json")
    parser.add_argument("--cdn", default="recovery/cdn/manifest.json")
    parser.add_argument("--phase4h", default="recovery/phase4h/recovery_manifest.json")
    parser.add_argument("--output", default="android-native/app/src/main/assets/resource_manifest.json")
    parser.add_argument("--placeholders", default="android-native/app/src/main/assets/placeholders")
    args = parser.parse_args()

    buildings = json.loads((ROOT / args.buildings).read_text(encoding="utf-8"))
    priorities = json.loads((ROOT / args.priorities).read_text(encoding="utf-8"))["libraries"]
    extracted = json.loads((ROOT / args.extracted).read_text(encoding="utf-8"))
    cdn = json.loads((ROOT / args.cdn).read_text(encoding="utf-8"))
    phase4h = json.loads((ROOT / args.phase4h).read_text(encoding="utf-8"))
    local = local_libraries()
    extracted_by_symbol = {}
    for entry in extracted:
        if entry.get("status") == "extracted" and entry.get("files"):
            extracted_by_symbol.setdefault(entry["symbol"], entry["files"])

    placeholder_paths = {}
    for category in COLORS:
        path = ROOT / args.placeholders / f"{category}.png"
        placeholder(category, path)
        placeholder_paths[category] = path

    entries = []

    def add(identifier, logical, category, file, provenance, status, replaces, compatibility):
        digest = sha256(ROOT / file) if file else None
        entries.append({
            "id": identifier,
            "logical_name": logical,
            "category": category,
            "file": file,
            "provenance": provenance,
            "sha256": digest,
            "status": status,
            "replaces": replaces,
            "engine_compatibility": compatibility,
        })

    for library, data in sorted(priorities.items()):
        category = data["category"].lower()
        category = {"edificios": "building", "unidades": "unit", "armas": "weapon", "misiones": "ui", "miniseries": "ui", "eventos": "decoration", "decoraciones": "decoration", "terrenos": "terrain", "vehículos": "unit", "sonidos": "sound", "fuentes": "font", "desconocido": "unknown"}.get(category, "unknown")
        if library in local:
            add(library, library, category, None, f"presente en assets/mods: {library}", "ORIGINAL", None, "biblioteca local")
        else:
            relative = placeholder_paths[category].relative_to(ROOT / "android-native/app/src/main/assets").as_posix()
            add(library, library, category, "android-native/app/src/main/assets/" + relative, "placeholder generado; biblioteca original no recuperada", "PLACEHOLDER", library, "temporal")

    for entry in cdn["entries"]:
        if entry.get("status") != "recovered":
            continue
        category = {"swf": "unit", "xml": "ui", "png": "ui"}.get(entry["detected_type"], "unknown")
        add(entry["original_url"], Path(entry["original_url"]).name, category, "recovery/cdn/" + entry["file"], f"Wayback CDN {entry['wayback_timestamp']}", "RECOVERED", None, "recurso recuperado")

    for entry in phase4h["entries"]:
        if entry.get("status") != "recovered" or entry.get("stored") is False:
            continue
        add(entry.get("original_url") or entry["file"], Path(entry["file"]).name, "weapon", "recovery/phase4h/recovered/" + entry["file"], f"Wayback CDN {entry.get('wayback_timestamp')}", "RECOVERED", None, "recurso recuperado")

    for entry in buildings:
        if not entry.get("code"):
            continue
        library = None
        symbol = None
        if entry.get("image"):
            symbol = entry["image"].split(".swf/", 1)[-1] if ".swf/" in entry["image"] else None
            library = entry["image"].split(".swf/", 1)[0].rsplit("/", 1)[-1] + ".swf" if ".swf/" in entry["image"] else None
        files = extracted_by_symbol.get(symbol or "", [])
        if files:
            add(entry["id"], entry["name"], "building", f"android-native/app/src/main/assets/extracted/{files[0]}", f"extraido de {library}", "ORIGINAL", None, "sprite extraido")
        elif library and library in local:
            add(entry["id"], entry["name"], "building", None, f"biblioteca local {library}; simbolo no extraido", "ORIGINAL", None, "biblioteca presente, sprite pendiente")
        else:
            add(entry["id"], entry["name"], "building", "android-native/app/src/main/assets/placeholders/building.png", "placeholder generado; sprite original no disponible", "PLACEHOLDER", entry["id"], "temporal")

    existing_ids = {entry["id"] for entry in entries}
    for entry in extracted:
        if entry.get("status") != "extracted" or not entry.get("files"):
            continue
        symbol = entry["symbol"]
        if symbol in existing_ids:
            continue
        file = "android-native/app/src/main/assets/extracted/" + entry["files"][0]
        if not (ROOT / file).exists():
            continue
        lowered = symbol.lower()
        category = "unknown"
        for token, value in (("unit_", "unit"), ("bldg_", "building"), ("weapon", "weapon"), ("railgun", "weapon"), ("fx", "fx"), ("terrain", "terrain"), ("tile", "terrain"), ("deco", "decoration"), ("icon", "ui")):
            if token in lowered:
                category = value
                break
        status = "RECOVERED" if str(entry.get("source", "")).startswith("recovered:") else "ORIGINAL"
        add(symbol, symbol, category, file, f"extraido de {entry.get('swf', '')}: {entry.get('source', '')}", status, None, "simbolo extraido disponible")
        existing_ids.add(symbol)

    output = {
        "schema_version": 1,
        "generated_at": datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat(),
        "rule": "Un recurso ORIGINAL o RECOVERED siempre tiene prioridad sobre PLACEHOLDER. GENERATED nunca se presenta como original.",
        "entries": entries,
    }
    destination = ROOT / args.output
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(output, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    counts = {}
    for entry in entries:
        counts[entry["status"]] = counts.get(entry["status"], 0) + 1
    print(json.dumps({"entries": len(entries), "status": counts, "placeholders": len(placeholder_paths)}))


if __name__ == "__main__":
    main()
