#!/usr/bin/env python3
import argparse
import collections
import glob
import json
import os
import re
from pathlib import Path

ASSET_PATTERN = re.compile(r'asset url="(assets/[^"]+?\.swf)/([^"]+)"')
LOAD_PATTERN = re.compile(r'<load asset="(assets/[^"]+?\.swf)"')
SWF_PATH_PATTERN = re.compile(r'(assets/[^"<>\s]+?\.swf)')


def scan(path):
    text = Path(path).read_text(encoding="utf-8", errors="replace")
    libraries = collections.Counter()
    symbols = collections.defaultdict(collections.Counter)
    for match in ASSET_PATTERN.finditer(text):
        library = os.path.basename(match.group(1))
        symbol = match.group(2)
        libraries[library] += 1
        symbols[library][symbol] += 1
    for match in LOAD_PATTERN.finditer(text):
        libraries[os.path.basename(match.group(1))] += 1
    for match in SWF_PATH_PATTERN.finditer(text):
        libraries[os.path.basename(match.group(1))] += 1
    return {
        "file": Path(path).name,
        "libraries": dict(libraries),
        "symbols": {library: dict(counter) for library, counter in symbols.items()},
    }


def main():
    parser = argparse.ArgumentParser(description="Cruza los manifiestos XML historicos con las bibliotecas ausentes")
    parser.add_argument("--xml", nargs="+", default=["recovery/cdn/manifests/*.xml"])
    parser.add_argument("--missing", default="docs/phase4/manifests/missing-resource-reconciliation.json")
    parser.add_argument("--output", default="recovery/cdn/references/xml-cross-reference.json")
    args = parser.parse_args()

    paths = []
    for pattern in args.xml:
        paths.extend(sorted(glob.glob(pattern)))
    revisions = [scan(path) for path in paths]

    all_libraries = collections.Counter()
    for revision in revisions:
        all_libraries.update(revision["libraries"])

    missing = json.loads(Path(args.missing).read_text(encoding="utf-8"))
    missing_libraries = missing["libraries"]
    cross = {}
    for library in missing_libraries:
        name = library[:-4] if library.lower().endswith(".swf") else library
        exact = all_libraries.get(library, 0)
        variants = {key: value for key, value in all_libraries.items() if key != library and key.lower().startswith(name.lower())}
        if exact or variants:
            cross[library] = {"exact_count": exact, "variant_counts": variants}

    railgun = collections.Counter()
    for revision in revisions:
        for library, symbols in revision["symbols"].items():
            for symbol in symbols:
                if "RailGun" in symbol:
                    railgun[f"{library}/{symbol}"] += 1
    missing_railgun = [entry["symbol"] for entry in missing["railgun"]]
    railgun_missing = {symbol: railgun.get(symbol, 0) for symbol in missing_railgun}

    output = {
        "sources": [revision["file"] for revision in revisions],
        "distinct_libraries": len(all_libraries),
        "top_libraries": all_libraries.most_common(50),
        "missing_libraries_referenced": cross,
        "railgun_symbols_in_manifests": dict(railgun),
        "railgun_missing_present": railgun_missing,
    }
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    Path(args.output).write_text(json.dumps(output, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print("bibliotecas distintas:", len(all_libraries))
    print("bibliotecas ausentes referenciadas:", len(cross))
    for name, info in list(cross.items())[:30]:
        print(" ", name, info)
    print("RailGun en manifiestos:", len(railgun))


if __name__ == "__main__":
    main()
