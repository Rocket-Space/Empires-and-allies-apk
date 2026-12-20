#!/usr/bin/env python3
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def main():
    parser = argparse.ArgumentParser(description="Elimina copias recuperadas que son duplicados exactos del repositorio")
    parser.add_argument("--manifest", default="recovery/phase4h/recovery_manifest.json")
    parser.add_argument("--comparison", default="recovery/phase4h/recovered/recovered_comparison.json")
    parser.add_argument("--output", default="recovery/phase4h/recovery_manifest.json")
    args = parser.parse_args()

    manifest = json.loads((ROOT / args.manifest).read_text(encoding="utf-8"))
    comparison = json.loads((ROOT / args.comparison).read_text(encoding="utf-8"))
    duplicates = {entry["file"]: entry for entry in comparison["entries"] if entry.get("status") == "DUPLICATE"}
    pruned = 0
    for entry in manifest["entries"]:
        if entry.get("file") in duplicates:
            path = ROOT / "recovery/phase4h/recovered" / entry["file"]
            entry["stored"] = False
            entry["status"] = "duplicate"
            entry["duplicate_of"] = duplicates[entry["file"]]["local_duplicates"]
            entry["sha256"] = duplicates[entry["file"]]["sha256"]
            entry["md5"] = duplicates[entry["file"]]["md5"]
            if path.exists():
                path.unlink()
                pruned += 1
    manifest["totals"] = {
        "candidates": len(manifest["entries"]),
        "stored": sum(1 for entry in manifest["entries"] if entry.get("stored") is not False),
        "duplicates": sum(1 for entry in manifest["entries"] if entry.get("status") == "duplicate"),
        "pruned_files": pruned,
    }
    manifest["note"] = "Los duplicados exactos del repositorio se registran pero no se almacenan dos veces."
    (ROOT / args.output).write_text(json.dumps(manifest, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(manifest["totals"]))


if __name__ == "__main__":
    main()
