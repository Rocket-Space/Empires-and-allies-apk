from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

from swf import read_swf

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "build" / "generated"


def main() -> int:
    files = sorted(p for p in ROOT.rglob("*.swf") if ".git" not in p.parts)
    records = []
    symbols: dict[str, list[dict]] = {}
    totals: Counter[str] = Counter()
    errors = []
    for path in files:
        try:
            swf = read_swf(path)
        except Exception as exc:
            errors.append({"file": str(path.relative_to(ROOT)), "error": str(exc)})
            continue
        counts = swf.tag_counts()
        totals.update(counts)
        rel = str(path.relative_to(ROOT))
        records.append(
            {
                "file": rel,
                "bytes": swf.size,
                "sha256": swf.sha256,
                "signature": swf.signature,
                "version": swf.version,
                "fps": round(swf.fps, 3),
                "frames": swf.frames,
                "tags": counts,
            }
        )
        named = swf.symbols()
        if named:
            symbols[rel] = [{"id": tag_id, "name": name} for tag_id, name in named]
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "swf-index.json").write_text(
        json.dumps({"files": records, "errors": errors, "totals": dict(sorted(totals.items()))}, indent=1)
    )
    (OUT / "symbols.json").write_text(json.dumps(symbols, indent=1))
    unique_hashes = {r["sha256"] for r in records}
    print(f"SWF indexados: {len(records)}")
    print(f"SWF únicos: {len(unique_hashes)}")
    print(f"SWF con símbolos: {len(symbols)}")
    print(f"Símbolos declarados: {sum(len(v) for v in symbols.values())}")
    print(f"Errores: {len(errors)}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
