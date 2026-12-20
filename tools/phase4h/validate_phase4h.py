#!/usr/bin/env python3
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "recovery" / "phase4h"
COMMIT = "871c9462063907fbe3bd49c2dbef7b49831e2957"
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
    inventory = json.loads((ROOT / "recovery/phase4g/revisions/revision_inventory.json").read_text(encoding="utf-8"))
    for entry in inventory["entries"]:
        path = ROOT / entry["recovered_file"]
        check(path.exists(), f"falta original {entry['recovered_file']}")
        if path.exists():
            check(digest(path, "sha256") == entry["sha256"], f"sha256 alterado {entry['recovered_file']}")
            check(digest(path, "md5") == entry["md5"], f"md5 alterado {entry['recovered_file']}")

    manifest = json.loads((BASE / "recovery_manifest.json").read_text(encoding="utf-8"))
    seen = set()
    for entry in manifest["entries"]:
        if entry.get("stored") is False:
            check(entry.get("duplicate_of"), f"duplicado sin destino {entry.get('file')}")
            continue
        path = BASE / "recovered" / entry["file"]
        check(path.exists(), f"falta recuperado {entry['file']}")
        if not path.exists():
            continue
        check(digest(path, "sha256") == entry["sha256"], f"sha256 distinto {entry['file']}")
        check(entry["sha256"] not in seen, f"duplicado almacenado {entry['file']}")
        seen.add(entry["sha256"])
        match = re.search(r"/assets/hashed/([0-9a-f]{32})\.", entry.get("original_url", ""))
        if match:
            check(digest(path, "md5") == match.group(1), f"MD5 no coincide con la ruta {entry['file']}")

    json_files = sorted(BASE.rglob("*.json"))
    for path in json_files:
        try:
            json.loads(path.read_text(encoding="utf-8"))
        except Exception as error:
            ERRORS.append(f"JSON invalido {path.relative_to(ROOT)}: {error}")

    priorities = json.loads((BASE / "catalog" / "library_priorities.json").read_text(encoding="utf-8"))
    check(priorities["total_libraries"] == 161, f"bibliotecas {priorities['total_libraries']} != 161")
    check(all(not entry["recovered"] for entry in priorities["libraries"].values()), "una biblioteca se declara recuperada sin archivo")

    railgun = json.loads((BASE / "railgun" / "railgun_recovery.json").read_text(encoding="utf-8"))
    check(railgun["targets"] == 24, f"RailGun {railgun['targets']} != 24")

    symbols = json.loads((ROOT / "recovery/phase4g/missing_symbols/symbol_resolution.json").read_text(encoding="utf-8"))
    check(symbols["targets"] == 77, f"simbolos {symbols['targets']} != 77")

    swfs = json.loads((ROOT / "recovery/phase4g/missing_swf/swf_resolution.json").read_text(encoding="utf-8"))
    check(swfs["total"] == 2069, f"SWF {swfs['total']} != 2069")

    extracted = json.loads((BASE / "extracted" / "manifest.json").read_text(encoding="utf-8"))
    for entry in extracted["entries"]:
        for image in entry["images"]:
            check(image.get("symbol_id") is not None, f"simbolo sin id {image['symbol']}")
            path = ROOT / image["file"]
            check(path.exists(), f"falta extraido {image['file']}")
            if path.exists():
                check(digest(path, "sha256") == image["sha256"], f"sha256 extraido distinto {image['file']}")

    status = subprocess.check_output(["git", "status", "--porcelain"], cwd=ROOT, text=True)
    protected = ("android-native/", "native/", "gradle", ".gradle", "build.gradle", "settings.gradle", "apk")
    for line in status.splitlines():
        target = line[3:].strip()
        check(not any(token in target for token in protected), f"archivo protegido modificado: {target}")

    if ERRORS:
        print(f"FALLOS: {len(ERRORS)}")
        for error in ERRORS:
            print(" -", error)
        return 1
    print(f"OK: {len(json_files)} JSON, {len(seen)} recuperados almacenados, 161 bibliotecas, 24 RailGun, 77 simbolos, 2069 SWF")
    return 0


if __name__ == "__main__":
    sys.exit(main())
