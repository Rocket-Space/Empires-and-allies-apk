#!/usr/bin/env python3
import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "extract"))
sys.path.insert(0, str(ROOT / "tools" / "phase4g"))

from abc_parser import parse_abc  # noqa: E402
from swf import read_swf  # noqa: E402


def zgame_paths():
    paths = {
        "109338": ROOT / "assets/ZGame.109338.swf",
        "107829": ROOT / "mods/gameRevision_107829_swf/assets/ZGame.109338_tracer2.swf",
    }
    inventory = json.loads((ROOT / "recovery/phase4g/revisions/revision_inventory.json").read_text(encoding="utf-8"))
    for entry in inventory["entries"]:
        paths[entry["revision"]] = ROOT / entry["recovered_file"]
    return paths


def index_zgame(path, revision):
    swf = read_swf(path)
    symbols = {name for _, name in swf.symbols()}
    classes = set()
    strings = set()
    for tag in swf.tags:
        if tag.code != 82:
            continue
        abc = parse_abc(tag.payload)
        classes.update(abc["classes"])
        strings.update(abc["strings"])
        for data in abc["classes"].values():
            classes.update(data["methods"])
    return {"symbols": symbols, "classes": classes, "strings": strings, "source": f"ZGame.{revision}.swf"}


def index_local():
    entries = []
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
                    entries.append({"symbol": symbol, "file": path.relative_to(ROOT).as_posix(), "source": "local-swf"})
    return entries


def index_recovered():
    entries = []
    path = ROOT / "recovery/phase4g/extracted/manifest.json"
    if not path.exists():
        return entries
    data = json.loads(path.read_text(encoding="utf-8"))
    for item in data["entries"]:
        for image in item["images"]:
            entries.append({"symbol": image["symbol"], "file": item["source"], "source": "recovered-swf"})
        for name in item["abc_classes"]:
            entries.append({"symbol": name, "file": item["source"], "source": "recovered-swf-class"})
    return entries


def main():
    parser = argparse.ArgumentParser(description="Auditoria individual de los 77 simbolos sin resolver de Fase 4F")
    parser.add_argument("--unexplained", default="recovery/cdn/references/unexplained-95-reconciliation.json")
    parser.add_argument("--output", default="recovery/phase4g/missing_symbols/symbol_resolution.json")
    parser.add_argument("--report", default="recovery/phase4g/missing_symbols/SYMBOLS_REPORT.md")
    args = parser.parse_args()

    previous = json.loads((ROOT / args.unexplained).read_text(encoding="utf-8"))
    targets = [entry for entry in previous["entries"] if entry["status"] == "UNRESOLVED"]

    local = index_local()
    recovered = index_recovered()
    zgame = []
    for revision, path in zgame_paths().items():
        if path.exists():
            index = index_zgame(path, revision)
            for symbol in index["symbols"]:
                zgame.append({"symbol": symbol, "file": index["source"], "source": "zgame-symbol"})
            for name in index["classes"]:
                zgame.append({"symbol": name, "file": index["source"], "source": "zgame-class"})
            for value in index["strings"]:
                zgame.append({"symbol": value, "file": index["source"], "source": "zgame-string"})

    all_entries = local + recovered + zgame
    exact_index = {}
    folded_index = {}
    stem_index = {}
    for entry in all_entries:
        exact_index.setdefault(entry["symbol"], []).append(entry)
        folded_index.setdefault(entry["symbol"].casefold(), []).append(entry)
        stem_index.setdefault(entry["symbol"].rsplit(".", 1)[0].casefold(), []).append(entry)

    results = []
    summary = {"FOUND_EXACT": 0, "FOUND_CASE_INSENSITIVE": 0, "FOUND_STEM": 0, "CLASS_REFERENCE_ONLY": 0, "UNRESOLVED": 0}
    for target in targets:
        symbol = target["symbol"]
        exact = exact_index.get(symbol, [])
        folded = folded_index.get(symbol.casefold(), []) if not exact else []
        stem = stem_index.get(symbol.rsplit(".", 1)[0].casefold(), []) if not exact and not folded else []
        class_refs = []
        if not exact and not folded and not stem:
            needle = symbol.rsplit(".", 1)[0].casefold()
            class_refs = [entry for entry in zgame if needle and needle in entry["symbol"].casefold()][:10]
        if exact:
            status = "FOUND_EXACT"
        elif folded:
            status = "FOUND_CASE_INSENSITIVE"
        elif stem:
            status = "FOUND_STEM"
        elif class_refs:
            status = "CLASS_REFERENCE_ONLY"
        else:
            status = "UNRESOLVED"
        summary[status] += 1
        results.append({
            "swf": target["swf"],
            "symbol": symbol,
            "status": status,
            "exact_matches": exact[:10],
            "case_insensitive_matches": folded[:10],
            "stem_matches": stem[:10],
            "class_references": class_refs,
            "content_hash_comparison": "No disponible: no se conoce el contenido original del simbolo ausente.",
        })
    output = {
        "targets": len(results),
        "summary": summary,
        "sources": {
            "local_swf_symbols": len(local),
            "recovered_swf_entries": len(recovered),
            "zgame_entries": len(zgame),
            "zgame_revisions": sorted({entry["file"] for entry in zgame}),
        },
        "results": results,
    }
    destination = ROOT / args.output
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(output, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")

    lines = [
        "# Fase 4G - Auditoria de los 77 simbolos restantes",
        "",
        "Partida de `recovery/cdn/references/unexplained-95-reconciliation.json` (Fase 4F): 77 en estado UNRESOLVED.",
        "Se buscaron coincidencias exactas, case-insensitive, por stem y referencias de clase en ZGame, SWF recuperados y bibliotecas locales.",
        "",
        "## Resumen",
        "",
        "| Estado | Simbolos |",
        "| --- | ---: |",
    ]
    for status in ("FOUND_EXACT", "FOUND_CASE_INSENSITIVE", "FOUND_STEM", "CLASS_REFERENCE_ONLY", "UNRESOLVED"):
        lines.append(f"| {status} | {summary[status]} |")
    lines.extend([
        "",
        "Ninguna coincidencia por nombre se declara equivalencia de contenido. Cuando el contenido original no se conoce no se puede comparar el hash.",
        "",
        "## Detalle",
        "",
        "| SWF declarado | Simbolo | Estado | Evidencia |",
        "| --- | --- | --- | --- |",
    ])
    for result in results:
        evidence = result["exact_matches"] or result["case_insensitive_matches"] or result["stem_matches"] or result["class_references"]
        text = "; ".join(f"{item['source']}:{item['file']}" for item in evidence[:3]) if evidence else "-"
        lines.append(f"| {result['swf']} | {result['symbol']} | {result['status']} | {text} |")
    (ROOT / args.report).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps(summary))


if __name__ == "__main__":
    main()
