#!/usr/bin/env python3
import argparse
import collections
import glob
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "extract"))

from swf import read_swf  # noqa: E402


def local_symbol_index():
    index = collections.defaultdict(list)
    for base in ("assets", "mods"):
        for dirpath, _, names in os.walk(ROOT / base):
            for name in names:
                if not name.lower().endswith(".swf"):
                    continue
                path = Path(dirpath) / name
                try:
                    swf = read_swf(path)
                except Exception:
                    continue
                for _, symbol in swf.symbols():
                    index[symbol].append(path.relative_to(ROOT).as_posix())
    return index


def main():
    parser = argparse.ArgumentParser(description="Resuelve las 95 referencias de simbolo no explicadas de la Fase 4E")
    parser.add_argument("--input", default="recovery/cdn/references/unexplained-95.json")
    parser.add_argument("--xml", default="recovery/cdn/manifests/*.xml")
    parser.add_argument("--inspection", default="recovery/cdn/references/swf-inspection.json")
    parser.add_argument("--output", default="recovery/cdn/references/unexplained-95-reconciliation.json")
    args = parser.parse_args()

    references = json.loads(Path(args.input).read_text(encoding="utf-8"))
    index = local_symbol_index()
    manifest_text = {}
    for path in glob.glob(args.xml):
        manifest_text[Path(path).name] = Path(path).read_text(encoding="utf-8", errors="replace")
    recovered_symbols = collections.defaultdict(list)
    for item in json.loads(Path(args.inspection).read_text(encoding="utf-8")):
        for symbol in item["symbols"]:
            recovered_symbols[symbol["name"]].append(Path(item["path"]).name)

    results = []
    summary = collections.Counter()
    for reference in references:
        symbol = reference["symbol"]
        local = index.get(symbol, [])
        in_recovered = recovered_symbols.get(symbol, [])
        in_manifests = [name for name, text in manifest_text.items() if symbol and symbol in text]
        same_library = [path for path in local if Path(path).name == reference["swf"]]
        other_library = [path for path in local if Path(path).name != reference["swf"]]
        if same_library:
            status = "FOUND_IN_DECLARED_LIBRARY"
        elif other_library:
            status = "FOUND_IN_OTHER_LIBRARY"
        elif in_recovered:
            status = "FOUND_IN_RECOVERED_SWF"
        elif in_manifests:
            status = "REFERENCED_IN_HISTORICAL_MANIFEST"
        elif not symbol or symbol == ".png":
            status = "MALFORMED_REFERENCE"
        else:
            status = "UNRESOLVED"
        summary[status] += 1
        results.append({
            "swf": reference["swf"],
            "symbol": symbol,
            "status": status,
            "local_matches": local,
            "other_library_matches": other_library,
            "recovered_matches": in_recovered,
            "manifest_references": in_manifests,
        })

    output = {"summary": dict(summary), "total": len(results), "entries": results}
    Path(args.output).write_text(json.dumps(output, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(dict(summary), indent=1))
    for entry in results:
        if entry["status"] not in ("UNRESOLVED",):
            print(entry["status"], entry["swf"], entry["symbol"], entry["local_matches"][:2] or entry["recovered_matches"] or entry["manifest_references"])


if __name__ == "__main__":
    main()
