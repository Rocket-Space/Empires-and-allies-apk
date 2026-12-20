#!/usr/bin/env python3
import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "extract"))

from swf import read_swf  # noqa: E402


def digest(path, algorithm):
    function = hashlib.sha256 if algorithm == "sha256" else hashlib.md5
    value = function()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            value.update(chunk)
    return value.hexdigest()


def main():
    parser = argparse.ArgumentParser(description="Compara las bibliotecas recuperadas con el repositorio y el indice hash:ruta")
    parser.add_argument("--manifest", default="recovery/phase4h/recovery_manifest.json")
    parser.add_argument("--index", default="recovery/phase4g/index_recovery/combined-hash-index.json")
    parser.add_argument("--revisions", default="recovery/phase4g/revisions/revision_inventory.json")
    parser.add_argument("--output", default="recovery/phase4h/recovered/recovered_comparison.json")
    args = parser.parse_args()

    manifest = json.loads((ROOT / args.manifest).read_text(encoding="utf-8"))
    index = json.loads((ROOT / args.index).read_text(encoding="utf-8"))
    revisions = json.loads((ROOT / args.revisions).read_text(encoding="utf-8"))

    local = {}
    for base in ("assets", "mods"):
        for dirpath, _, names in os.walk(ROOT / base):
            for name in names:
                if name.lower().endswith(".swf"):
                    path = Path(dirpath) / name
                    local.setdefault(digest(path, "sha256"), []).append(path.relative_to(ROOT).as_posix())
    revision_hashes = {entry["sha256"]: f"ZGame.{entry['revision']}" for entry in revisions["entries"]}

    entries = []
    for entry in manifest["entries"]:
        if entry["status"] != "recovered":
            continue
        path = ROOT / "recovery/phase4h/recovered" / entry["file"]
        sha = digest(path, "sha256")
        md5 = digest(path, "md5")
        logical = [record["logical_path"] for record in index["entries"].get(md5, [])]
        duplicates = local.get(sha, [])
        if sha in revision_hashes:
            duplicates = duplicates + [revision_hashes[sha]]
        symbols = []
        tag_counts = {}
        try:
            swf = read_swf(path)
            symbols = [name for _, name in swf.symbols()]
            tag_counts = swf.tag_counts()
        except Exception as error:
            entries.append({"file": entry["file"], "error": str(error), "status": "INVALID"})
            continue
        entries.append({
            "file": entry["file"],
            "source_url": entry["url"],
            "original_url": entry["original_url"],
            "sha256": sha,
            "md5": md5,
            "size": path.stat().st_size,
            "symbols": len(symbols),
            "symbol_samples": symbols[:10],
            "tag_kinds": len(tag_counts),
            "hash_index_logical_paths": logical,
            "identified_as": logical[0] if logical else None,
            "local_duplicates": duplicates,
            "status": "DUPLICATE" if duplicates else ("IDENTIFIED_NEW" if logical else "NEW"),
        })
    output = {
        "total": len(entries),
        "status": {name: sum(1 for entry in entries if entry.get("status") == name) for name in ("DUPLICATE", "IDENTIFIED_NEW", "NEW", "INVALID")},
        "entries": entries,
    }
    (ROOT / args.output).write_text(json.dumps(output, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(output["status"]))
    for entry in entries:
        if entry.get("status") != "DUPLICATE":
            print(entry["status"], entry["file"], entry.get("identified_as"), entry.get("sha256", "")[:12])


if __name__ == "__main__":
    main()
