#!/usr/bin/env python3
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "recovery" / "phase4g"
ERRORS = []


def check(condition, message):
    if not condition:
        ERRORS.append(message)


def digest(path, algorithm):
    function = hashlib.sha256 if algorithm == "sha256" else hashlib.md5
    value = function()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            value.update(chunk)
    return value.hexdigest()


def main():
    inventory = json.loads((BASE / "revisions" / "revision_inventory.json").read_text(encoding="utf-8"))
    hashes = set()
    for entry in inventory["entries"]:
        path = ROOT / entry["recovered_file"]
        check(path.exists(), f"falta {entry['recovered_file']}")
        if not path.exists():
            continue
        check(path.stat().st_size == entry["size"], f"tamano distinto en {entry['recovered_file']}")
        check(digest(path, "sha256") == entry["sha256"], f"sha256 distinto en {entry['recovered_file']}")
        check(digest(path, "md5") == entry["md5"], f"md5 distinto en {entry['recovered_file']}")
        check(entry["sha256"] not in hashes, f"duplicado {entry['recovered_file']}")
        hashes.add(entry["sha256"])
        check(not entry["duplicates"], f"duplicados declarados en {entry['recovered_file']}")

    json_files = sorted(BASE.rglob("*.json"))
    for path in json_files:
        try:
            json.loads(path.read_text(encoding="utf-8"))
        except Exception as error:
            ERRORS.append(f"JSON invalido {path.relative_to(ROOT)}: {error}")

    railgun = json.loads((BASE / "railgun" / "railgun_audit.json").read_text(encoding="utf-8"))
    allowed = {"EXACT_MATCH", "FUNCTIONAL_EQUIVALENT", "VISUAL_EQUIVALENT", "STRUCTURAL_CANDIDATE", "UNRESOLVED"}
    check(len(railgun["results"]) == 24, "RailGun no tiene 24 resultados")
    for result in railgun["results"]:
        check(result["classification"] in allowed, f"clasificacion RailGun invalida: {result['classification']}")

    symbols = json.loads((BASE / "missing_symbols" / "symbol_resolution.json").read_text(encoding="utf-8"))
    check(symbols["targets"] == 77, f"simbolos: {symbols['targets']} != 77")

    swfs = json.loads((BASE / "missing_swf" / "swf_resolution.json").read_text(encoding="utf-8"))
    check(swfs["total"] == 2069, f"SWF: {swfs['total']} != 2069")
    check(sum(swfs["summary"].values()) == 2069, "resumen SWF no suma 2069")

    extracted = json.loads((BASE / "extracted" / "manifest.json").read_text(encoding="utf-8"))
    cdn = json.loads((ROOT / "recovery" / "cdn" / "manifest.json").read_text(encoding="utf-8"))
    cdn_hashes = {entry["sha256"] for entry in cdn["entries"]}
    for entry in extracted["entries"]:
        check(entry["manifest_sha256"] in cdn_hashes, f"origen no esta en el manifiesto CDN: {entry['source']}")
        for image in entry["images"]:
            for name in image.get("files", []):
                path = ROOT / "recovery" / "phase4g" / "extracted" / Path(entry["source"]).stem / "images" / name
                check(path.exists(), f"falta imagen extraida {path.relative_to(ROOT)}")

    if ERRORS:
        print(f"FALLOS: {len(ERRORS)}")
        for error in ERRORS:
            print(" -", error)
        return 1
    print(f"OK: {len(inventory['entries'])} revisiones, {len(json_files)} JSON, 24 RailGun, 77 simbolos, 2069 SWF, {len(extracted['entries'])} SWF extraidos")
    return 0


if __name__ == "__main__":
    sys.exit(main())
