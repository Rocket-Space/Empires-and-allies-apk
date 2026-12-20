#!/usr/bin/env python3
import argparse
import collections
import hashlib
import json
import os
import re
from pathlib import Path

HASHED = re.compile(r"/assets/hashed/([0-9a-f]{32})\.([a-z0-9]+)", re.IGNORECASE)
HASH_INDEX = re.compile(r"^([0-9a-f]{32}):(.+)$")


def load_hash_index(path):
    index = {}
    if not path:
        return index
    for line in Path(path).read_text(encoding="utf-8", errors="replace").splitlines():
        match = HASH_INDEX.match(line.strip())
        if match:
            index[match.group(1)] = match.group(2)
    return index


def md5(path):
    digest = hashlib.md5()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main():
    parser = argparse.ArgumentParser(description="Cruza los hashes MD5 del CDN archivado con los archivos locales")
    parser.add_argument("--cdx", nargs="+", default=[
        "recovery/cdn/references/cdx-empire-zc.json",
        "recovery/cdn/references/cdx-empire-s.json",
        "recovery/cdn/references/cdx-empire-static.json",
        "recovery/cdn/references/cdx-zgncdn-swf.json",
    ])
    parser.add_argument("--roots", nargs="+", default=["assets", "mods"])
    parser.add_argument("--hash-index", nargs="+", default=[
        "assets/29oct2012/gameSettings.xml",
        "mods/gameRevision_107829_settings/assets/29oct2012/gameSettings.xml",
    ])
    parser.add_argument("--output", default="recovery/cdn/references/archived-hashed-vs-local.json")
    args = parser.parse_args()

    hash_index = {}
    for path in args.hash_index:
        for digest, logical in load_hash_index(path).items():
            hash_index.setdefault(digest, []).append({"source": path, "logical_path": logical})

    archived = {}
    for path in args.cdx:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        for entry in data["entries"]:
            match = HASHED.search(entry["original"])
            if not match:
                continue
            digest = match.group(1).lower()
            record = archived.setdefault(digest, {
                "md5": digest,
                "extension": match.group(2).lower(),
                "logical_paths": hash_index.get(digest, []),
                "captures": [],
            })
            record["captures"].append({
                "timestamp": entry["timestamp"],
                "url": entry["original"],
                "statuscode": entry.get("statuscode"),
                "mimetype": entry.get("mimetype"),
                "length": entry.get("length"),
            })

    local = collections.defaultdict(list)
    for root in args.roots:
        for dirpath, _, names in os.walk(root):
            for name in names:
                path = Path(dirpath) / name
                local[md5(path)].append(path.as_posix())

    matches = {digest: local[digest] for digest in archived if digest in local}
    prompt_hashes = {
        "29b81c380104894d9c085ce4ec94f841": {
            "local": local.get("29b81c380104894d9c085ce4ec94f841", []),
            "logical_paths": hash_index.get("29b81c380104894d9c085ce4ec94f841", []),
        },
        "10dceca1d45bac78fa01a0f7d5a11cd0": {
            "local": local.get("10dceca1d45bac78fa01a0f7d5a11cd0", []),
            "logical_paths": hash_index.get("10dceca1d45bac78fa01a0f7d5a11cd0", []),
        },
    }
    by_extension = collections.Counter(record["extension"] for record in archived.values())
    matched_by_extension = collections.Counter(archived[digest]["extension"] for digest in matches)
    with_logical = sum(1 for record in archived.values() if record["logical_paths"])
    output = {
        "archived_hashed_total": len(archived),
        "archived_by_extension": dict(by_extension),
        "archived_with_logical_path": with_logical,
        "local_files_indexed": sum(len(paths) for paths in local.values()),
        "matched_total": len(matches),
        "matched_by_extension": dict(matched_by_extension),
        "prompt_url_hashes": prompt_hashes,
        "matches": matches,
        "archived": archived,
    }
    Path(args.output).write_text(json.dumps(output, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print("archivados:", len(archived), dict(by_extension))
    print("coinciden con el repo:", len(matches), dict(matched_by_extension))
    print("hashes del prompt:", prompt_hashes)


if __name__ == "__main__":
    main()
