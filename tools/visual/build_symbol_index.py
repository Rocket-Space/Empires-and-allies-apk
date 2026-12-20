from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "extract"))

from swf import read_swf

BITMAP_TAGS = {6, 20, 21, 35, 36}
SPRITE_TAGS = {39}
SHAPE_TAGS = {2, 22, 32, 83}
MORPH_TAGS = {46, 84}
TEXT_TAGS = {10, 11, 33, 37, 48, 75, 91}


def tag_kind(code: int) -> str:
    if code in BITMAP_TAGS:
        return "bitmap"
    if code in SPRITE_TAGS:
        return "sprite"
    if code in SHAPE_TAGS:
        return "shape"
    if code in MORPH_TAGS:
        return "morph"
    if code in TEXT_TAGS:
        return "text"
    return "other"


def read_string(data: bytes, offset: int) -> tuple[str, int]:
    end = data.find(b"\0", offset)
    if end < 0:
        return "", len(data)
    return data[offset:end].decode("utf-8", "replace"), end + 1


def parse_imports(payload: bytes, code: int) -> dict:
    url, offset = read_string(payload, 0)
    if code == 71:
        offset += 2
    count = int.from_bytes(payload[offset:offset + 2], "little")
    offset += 2
    symbols = []
    for _ in range(count):
        tag_id = int.from_bytes(payload[offset:offset + 2], "little")
        offset += 2
        name, offset = read_string(payload, offset)
        symbols.append([name, tag_id])
    return {"url": url, "symbols": symbols}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default=str(ROOT / "build" / "visual-catalog" / "symbol-index.json"))
    args = parser.parse_args()
    out = Path(args.out)
    files = sorted(path for path in ROOT.rglob("*.swf") if ".git" not in path.parts and "build" not in path.parts)
    records = []
    kinds_total: Counter[str] = Counter()
    symbols_total = 0
    imports_total = 0
    errors = []
    for index, path in enumerate(files, start=1):
        try:
            swf = read_swf(path)
        except Exception as exc:
            errors.append({"file": path.relative_to(ROOT).as_posix(), "error": str(exc)})
            continue
        exported = {}
        for tag_id, name in swf.symbols():
            exported[tag_id] = name
        kinds = {}
        for tag in swf.walk():
            if tag.code in BITMAP_TAGS | SPRITE_TAGS | SHAPE_TAGS | MORPH_TAGS | TEXT_TAGS and len(tag.payload) >= 2:
                tag_id = int.from_bytes(tag.payload[:2], "little")
                kinds[tag_id] = tag_kind(tag.code)
        symbols = []
        for tag_id, name in sorted(exported.items(), key=lambda pair: pair[1]):
            kind = kinds.get(tag_id, "unknown")
            kinds_total[kind] += 1
            symbols.append([name, tag_id, kind])
        imports = []
        for tag in swf.tags:
            if tag.code in (57, 71):
                try:
                    imports.append(parse_imports(tag.payload, tag.code))
                except Exception as exc:
                    errors.append({"file": path.relative_to(ROOT).as_posix(), "import_error": str(exc)})
        symbols_total += len(symbols)
        imports_total += len(imports)
        records.append({
            "file": path.relative_to(ROOT).as_posix(),
            "sha256": swf.sha256,
            "bytes": swf.size,
            "version": swf.version,
            "fps": round(swf.fps, 3),
            "frames": swf.frames,
            "symbols": symbols,
            "imports": imports,
        })
        if index % 100 == 0:
            print(f"{index}/{len(files)}", flush=True)
    index_data = {
        "swf_count": len(records),
        "unique_hashes": len({record["sha256"] for record in records}),
        "symbols": symbols_total,
        "imports": imports_total,
        "symbol_kinds": dict(sorted(kinds_total.items())),
        "errors": errors,
        "files": records,
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(index_data, indent=0))
    print(json.dumps({key: value for key, value in index_data.items() if key != "files"}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
