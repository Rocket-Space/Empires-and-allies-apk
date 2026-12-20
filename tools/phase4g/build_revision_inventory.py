#!/usr/bin/env python3
import argparse
import datetime
import hashlib
import json
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "extract"))
sys.path.insert(0, str(ROOT / "tools" / "phase4f"))

from swf import read_swf  # noqa: E402
from inspect_swf import header_info  # noqa: E402

EXTRA_REVISIONS = ["29603", "30308", "38706", "61388", "74261", "78038", "78846", "95596", "96081", "96723"]
BASE_REVISIONS = {
    "109338": "assets/ZGame.109338.swf",
    "107829": "mods/gameRevision_107829_swf/assets/ZGame.109338_tracer2.swf",
}


def digest(path, algorithm):
    function = hashlib.sha256 if algorithm == "sha256" else hashlib.md5
    value = function()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            value.update(chunk)
    return value.hexdigest()


def readme_dates(source):
    dates = {}
    if not source.exists():
        return dates
    for line in source.read_text(encoding="utf-8", errors="replace").splitlines():
        match = re.match(r"\|\s*\[?(\d+)\]?[^|]*\|\s*([^|]+?)\s*\|", line)
        if match:
            value = match.group(2).strip()
            dates[match.group(1)] = None if value.lower() == "unknown" else value
    return dates


def summarize(path):
    swf = read_swf(path)
    symbols = {name for _, name in swf.symbols()}
    return {
        "header": header_info(path),
        "size": path.stat().st_size,
        "tags": len(list(swf.walk())),
        "tag_counts": swf.tag_counts(),
        "symbols": len(symbols),
        "symbol_names": symbols,
    }


def main():
    parser = argparse.ArgumentParser(description="Inventario de las 10 revisiones ZGame adicionales")
    parser.add_argument("--source", default="/data/data/com.termux/files/usr/tmp/opencode/phase4f-src/empires-revision-history")
    parser.add_argument("--commit", default="65e3255157d9b24040c1af5f216d05ce994f8890")
    parser.add_argument("--output", default="recovery/phase4g/revisions")
    args = parser.parse_args()

    source = Path(args.source)
    readme = source / "README.md"
    dates = readme_dates(readme)
    output = Path(args.output)
    originals = output / "originals"
    originals.mkdir(parents=True, exist_ok=True)

    base = {}
    for revision, relative in BASE_REVISIONS.items():
        path = ROOT / relative
        base[revision] = summarize(path)
        base[revision]["path"] = relative
        base[revision]["sha256"] = digest(path, "sha256")
        base[revision]["md5"] = digest(path, "md5")

    local_hashes = {}
    for relative in sorted(set(str(path.relative_to(ROOT)) for base_dir in ("assets", "mods") for path in (ROOT / base_dir).rglob("*.swf"))):
        path = ROOT / relative
        local_hashes.setdefault(digest(path, "sha256"), []).append(relative)

    entries = []
    for revision in EXTRA_REVISIONS:
        relative = f"assets/{revision}/ZGame.{revision}.swf"
        path = source / relative
        entry = {
            "revision": revision,
            "source_repository": "https://github.com/AcidCaos/empires-revision-history",
            "source_commit": args.commit,
            "source_commit_date": "2020-10-17",
            "retrieved_at": datetime.date.today().isoformat(),
            "source_url": f"https://raw.githubusercontent.com/AcidCaos/empires-revision-history/{args.commit}/{relative}",
            "blob_url": f"https://github.com/AcidCaos/empires-revision-history/blob/{args.commit}/{relative}",
            "game_revision_date": dates.get(revision),
            "date_source": "README.md de empires-revision-history" if revision in dates else None,
            "available": path.exists(),
            "size": path.stat().st_size if path.exists() else None,
            "sha256": digest(path, "sha256") if path.exists() else None,
            "md5": digest(path, "md5") if path.exists() else None,
        }
        if not path.exists():
            entry["classification"] = "UNAVAILABLE"
            entries.append(entry)
            continue
        info = summarize(path)
        entry.update({
            "header": info["header"],
            "tags": info["tags"],
            "tag_counts": info["tag_counts"],
            "symbols": info["symbols"],
        })
        duplicates = []
        for other in EXTRA_REVISIONS:
            if other == revision:
                continue
            other_path = source / f"assets/{other}/ZGame.{other}.swf"
            if other_path.exists() and digest(other_path, "sha256") == entry["sha256"]:
                duplicates.append(f"revision:{other}")
        duplicates.extend(f"local:{name}" for name in local_hashes.get(entry["sha256"], []))
        for name, base_info in base.items():
            if base_info["sha256"] == entry["sha256"]:
                duplicates.append(f"base:{name}")
        entry["duplicates"] = duplicates
        relations = {}
        for name, base_info in base.items():
            shared = info["symbol_names"] & base_info["symbol_names"]
            union = info["symbol_names"] | base_info["symbol_names"]
            relations[name] = {
                "same_sha256": base_info["sha256"] == entry["sha256"],
                "shared_symbols": len(shared),
                "symbol_jaccard": round(len(shared) / len(union), 4) if union else 0.0,
                "base_symbols": base_info["symbols"],
                "shared_tags": sorted(set(info["tag_counts"]) & set(base_info["tag_counts"])),
            }
        entry["relations"] = relations
        if duplicates:
            entry["classification"] = "VERIFIED_DUPLICATE"
        elif entry["header"]["signature"] in ("FWS", "CWS", "ZWS") and info["symbols"] > 0:
            entry["classification"] = "VERIFIED_INDEPENDENT"
        else:
            entry["classification"] = "UNVERIFIED"
        destination = originals / f"ZGame.{revision}.swf"
        shutil.copyfile(path, destination)
        entry["recovered_file"] = destination.resolve().relative_to(ROOT).as_posix()
        entries.append(entry)

    inventory = {
        "source_repository": "https://github.com/AcidCaos/empires-revision-history",
        "source_commit": args.commit,
        "source_commit_date": "2020-10-17",
        "base_revisions": {
            name: {
                "path": info["path"],
                "sha256": info["sha256"],
                "md5": info["md5"],
                "header": info["header"],
                "symbols": info["symbols"],
            }
            for name, info in base.items()
        },
        "entries": entries,
    }
    (output / "revision_inventory.json").write_text(json.dumps(inventory, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")

    lines = [
        "# Fase 4G - Inventario de revisiones ZGame",
        "",
        f"Fuente: `empires-revision-history`, commit `{args.commit}` (2020-10-17).",
        "Las fechas de revision proceden del README del repositorio cuando estan documentadas; `unknown` no se inventa.",
        "",
        "| Revision | Fecha | Tamano | SHA-256 (12) | MD5 (12) | Simbolos | Clasificacion | Duplicados |",
        "| --- | --- | ---: | --- | --- | ---: | --- | --- |",
    ]
    for entry in entries:
        lines.append(
            f"| {entry['revision']} | {entry.get('game_revision_date') or 'unknown'} | {entry.get('size') or 0} | "
            f"`{(entry.get('sha256') or '')[:12]}` | `{(entry.get('md5') or '')[:12]}` | {entry.get('symbols', 0)} | "
            f"{entry['classification']} | {', '.join(entry.get('duplicates') or []) or '-'} |"
        )
    lines.extend([
        "",
        "## Relacion con las revisiones base",
        "",
        "| Revision | vs 109338 (simbolos compartidos / Jaccard) | vs 107829 |",
        "| --- | --- | --- |",
    ])
    for entry in entries:
        if "relations" not in entry:
            continue
        first = entry["relations"]["109338"]
        second = entry["relations"]["107829"]
        lines.append(
            f"| {entry['revision']} | {first['shared_symbols']} / {first['symbol_jaccard']} | "
            f"{second['shared_symbols']} / {second['symbol_jaccard']} |"
        )
    lines.extend([
        "",
        "Un SHA-256 distinto, un directorio de revision distinto y un cliente SWF valido son la evidencia de independencia.",
        "El nombre del archivo no se usa como prueba.",
    ])
    (output / "REVISION_REPORT.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"{output / 'revision_inventory.json'}: {len(entries)} revisiones")
    for entry in entries:
        print(entry["revision"], entry["classification"], (entry.get("sha256") or "")[:12], entry.get("duplicates"))


if __name__ == "__main__":
    main()
