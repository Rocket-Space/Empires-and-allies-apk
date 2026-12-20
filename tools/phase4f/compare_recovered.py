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

THRESHOLDS = {
    "STRUCTURAL_MATCH": 0.9,
    "VISUAL_CANDIDATE": 0.3,
}


def sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def local_swfs():
    found = []
    for base in ("assets", "mods"):
        for dirpath, _, names in os.walk(ROOT / base):
            for name in names:
                if name.lower().endswith(".swf"):
                    found.append(Path(dirpath) / name)
    return sorted(found)


def classify(exact, jaccard, containment):
    if exact:
        return "EXACT_MATCH"
    if jaccard >= THRESHOLDS["STRUCTURAL_MATCH"] or containment >= 0.95:
        return "STRUCTURAL_MATCH"
    if jaccard >= THRESHOLDS["VISUAL_CANDIDATE"]:
        return "VISUAL_CANDIDATE"
    return "UNRELATED"


def main():
    parser = argparse.ArgumentParser(description="Compara SWF recuperados con los SWF del repositorio")
    parser.add_argument("--inspection", default="recovery/cdn/references/swf-inspection.json")
    parser.add_argument("--output", default="recovery/cdn/references/recovered-vs-repo.json")
    args = parser.parse_args()

    recovered = json.loads(Path(args.inspection).read_text(encoding="utf-8"))
    index = []
    for path in local_swfs():
        try:
            swf = read_swf(path)
            symbols = {name for _, name in swf.symbols()}
        except Exception:
            symbols = set()
        index.append({
            "path": path.relative_to(ROOT).as_posix(),
            "sha256": sha256(path),
            "size": path.stat().st_size,
            "symbols": sorted(symbols),
        })
    results = []
    for item in recovered:
        symbols = {symbol["name"] for symbol in item["symbols"]}
        matches = []
        for local in index:
            local_symbols = set(local["symbols"])
            exact = local["sha256"] == item["sha256"]
            if not symbols and not local_symbols and not exact:
                continue
            intersection = symbols & local_symbols
            union = symbols | local_symbols
            jaccard = len(intersection) / len(union) if union else 0.0
            containment = len(intersection) / len(symbols) if symbols else 0.0
            if exact or intersection:
                matches.append({
                    "path": local["path"],
                    "sha256": local["sha256"],
                    "exact": exact,
                    "shared_symbols": len(intersection),
                    "recovered_symbols": len(symbols),
                    "local_symbols": len(local_symbols),
                    "jaccard": round(jaccard, 4),
                    "containment": round(containment, 4),
                    "classification": classify(exact, jaccard, containment),
                })
        matches.sort(key=lambda entry: (entry["exact"], entry["jaccard"], entry["shared_symbols"]), reverse=True)
        best = matches[0] if matches else None
        results.append({
            "recovered": item["path"],
            "sha256": item["sha256"],
            "size": item["size"],
            "symbols": len(symbols),
            "best_match": best,
            "matches": matches[:10],
        })
    output = {
        "repository_swf_count": len(index),
        "repository_symbol_index": [
            {"path": entry["path"], "sha256": entry["sha256"], "symbols": len(entry["symbols"])}
            for entry in index
        ],
        "comparisons": results,
    }
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    Path(args.output).write_text(json.dumps(output, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    for result in results:
        best = result["best_match"]
        print(result["recovered"], "->", best["path"] if best else None, best["classification"] if best else "NO_MATCH", best["jaccard"] if best else "")


if __name__ == "__main__":
    main()
