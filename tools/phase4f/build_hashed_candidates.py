#!/usr/bin/env python3
import argparse
import collections
import json
import os
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description="Genera candidatos Wayback para simbolos ausentes con contenido hasheado indexado")
    parser.add_argument("--archived", default="recovery/cdn/references/archived-hashed-vs-local.json")
    parser.add_argument("--missing", default="docs/phase4/manifests/missing-resource-reconciliation.json")
    parser.add_argument("--output", default="recovery/cdn/references/candidates-missing-symbols.json")
    args = parser.parse_args()

    archived = json.loads(Path(args.archived).read_text(encoding="utf-8"))["archived"]
    by_basename = collections.defaultdict(list)
    for digest, record in archived.items():
        for logical in record["logical_paths"]:
            by_basename[os.path.basename(logical["logical_path"])].append((digest, logical["logical_path"], record))

    missing = json.loads(Path(args.missing).read_text(encoding="utf-8"))
    references = [entry for entry in missing["references"] if "phase1:missing_symbol" in entry["sources"]]

    candidates = []
    seen = set()
    matched = []
    for reference in references:
        for digest, logical, record in by_basename.get(reference["symbol"], []):
            if digest in seen:
                continue
            captures = [capture for capture in record["captures"] if capture.get("statuscode") == "200"]
            if not captures:
                continue
            capture = sorted(captures, key=lambda entry: entry["timestamp"])[0]
            seen.add(digest)
            candidates.append({
                "url": f"https://web.archive.org/web/{capture['timestamp']}id_/{capture['url']}",
                "original_url": capture["url"],
                "wayback_timestamp": capture["timestamp"],
                "category": "images",
                "filename": f"{digest}.png",
                "evidence": f"hash MD5 {digest} documentado como {logical} y referenciado por {reference['swf']}/{reference['symbol']}",
            })
            matched.append({
                "md5": digest,
                "logical_path": logical,
                "missing_swf": reference["swf"],
                "missing_symbol": reference["symbol"],
                "wayback_timestamp": capture["timestamp"],
            })

    output = {"entries": candidates, "matches": matched}
    Path(args.output).write_text(json.dumps(output, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{args.output}: {len(candidates)} candidatos para {len(matched)} referencias")


if __name__ == "__main__":
    main()
