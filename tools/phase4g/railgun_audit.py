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

CLASSIFICATION_ORDER = ["EXACT_MATCH", "FUNCTIONAL_EQUIVALENT", "VISUAL_EQUIVALENT", "STRUCTURAL_CANDIDATE", "UNRESOLVED"]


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
        for class_data in abc["classes"].values():
            classes.update(class_data["methods"])
    return {
        "symbols": {name for name in symbols if "railgun" in name.lower()},
        "classes": {name for name in classes if "railgun" in name.lower()},
        "strings": {name for name in strings if "railgun" in name.lower()},
    }


def index_local():
    symbols = {}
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
                    if "railgun" in symbol.lower():
                        symbols.setdefault(symbol, []).append(path.relative_to(ROOT).as_posix())
    return symbols


def main():
    parser = argparse.ArgumentParser(description="Auditoria individual de los 24 FX RailGun")
    parser.add_argument("--missing", default="docs/phase4/manifests/missing-resource-reconciliation.json")
    parser.add_argument("--output", default="recovery/phase4g/railgun/railgun_audit.json")
    parser.add_argument("--report", default="recovery/phase4g/railgun/RAILGUN_REPORT.md")
    args = parser.parse_args()

    missing = json.loads((ROOT / args.missing).read_text(encoding="utf-8"))
    targets = missing["railgun"]
    paths = zgame_paths()

    zgame_index = {}
    for revision, path in paths.items():
        if path.exists():
            zgame_index[revision] = index_zgame(path, revision)

    local_symbols = index_local()

    recovered = {}
    inspection = ROOT / "recovery/cdn/references/swf-inspection.json"
    if inspection.exists():
        for item in json.loads(inspection.read_text(encoding="utf-8")):
            recovered[Path(item["path"]).name] = {
                "symbols": sorted(entry["name"] for entry in item["symbols"] if "railgun" in entry["name"].lower()),
                "classes": sorted(name for abc in item["abc"] for name in abc["classes"] if "railgun" in name.lower()),
            }

    xml_references = {}
    cross = ROOT / "recovery/cdn/references/xml-cross-reference.json"
    if cross.exists():
        data = json.loads(cross.read_text(encoding="utf-8"))
        for key in data.get("railgun_symbols_in_manifests", {}):
            library, symbol = key.split("/", 1)
            xml_references.setdefault(symbol, []).append(library)

    all_known = {}
    for source, index in (("local", local_symbols),):
        for symbol, locations in index.items():
            all_known.setdefault(symbol, []).extend({"source": source, "file": location} for location in locations)
    for revision, index in zgame_index.items():
        for symbol in index["symbols"]:
            all_known.setdefault(symbol, []).append({"source": "zgame", "file": revision})
        for symbol in index["classes"]:
            all_known.setdefault(symbol, []).append({"source": "zgame-class", "file": revision})
    for symbol, libraries in xml_references.items():
        all_known.setdefault(symbol, []).extend({"source": "xml", "file": library} for library in libraries)

    results = []
    for entry in targets:
        symbol = entry["symbol"]
        library = entry["swf"]
        if symbol.startswith("Plant_RailGun_"):
            suffix = symbol[len("Plant_RailGun_"):]
        elif symbol.startswith("RailGun_White_"):
            suffix = symbol[len("RailGun_White_"):]
        else:
            suffix = symbol.split("RailGun_", 1)[-1]
        base_symbol = f"RailGun_{suffix}"
        yellow_symbol = f"RailGun_Yellow_{suffix}"
        exact = all_known.get(symbol, [])
        base = all_known.get(base_symbol, [])
        yellow = all_known.get(yellow_symbol, [])
        variants = sorted(name for name in all_known if name.endswith(suffix) and name != symbol and "RailGun" in name)
        if exact:
            classification = "EXACT_MATCH"
        elif base or yellow:
            classification = "STRUCTURAL_CANDIDATE"
        else:
            classification = "UNRESOLVED"
        evidence = []
        if exact:
            evidence.append(f"nombre exacto presente en {len(exact)} fuentes")
        if base:
            evidence.append(f"{base_symbol} presente en {len(base)} fuentes")
        if yellow:
            evidence.append(f"{yellow_symbol} presente en {len(yellow)} fuentes")
        if variants:
            evidence.append(f"variantes por sufijo: {', '.join(variants[:6])}")
        declared_matches = [match for match in base + yellow if match.get("file", "").endswith(library)]
        if not declared_matches:
            evidence.append(f"ningun candidato esta en la biblioteca declarada {library}")
        if not exact and not base and not yellow:
            evidence.append("sin definicion, clase, exportacion ni referencia en revisiones ZGame, SWF locales o recuperados")
        results.append({
            "symbol": symbol,
            "library": library,
            "base_symbol": base_symbol,
            "yellow_symbol": yellow_symbol,
            "exact_matches": exact,
            "base_matches": base,
            "yellow_matches": yellow,
            "candidate_in_declared_library": bool(declared_matches),
            "name_variants": variants,
            "classification": classification,
            "evidence": evidence,
            "limitations": [
                "La coincidencia por nombre no demuestra equivalencia funcional ni visual.",
                "No se ejecuta ni renderiza ningun SWF; no se declara VISUAL_EQUIVALENT.",
            ],
        })

    summary = {name: 0 for name in CLASSIFICATION_ORDER}
    for result in results:
        summary[result["classification"]] += 1
    output = {
        "targets": len(results),
        "summary": summary,
        "zgame_revisions_scanned": sorted(zgame_index),
        "zgame_railgun_symbols": {revision: sorted(index["symbols"]) for revision, index in zgame_index.items() if index["symbols"]},
        "zgame_railgun_classes": {revision: sorted(index["classes"]) for revision, index in zgame_index.items() if index["classes"]},
        "zgame_railgun_strings": {revision: sorted(index["strings"])[:50] for revision, index in zgame_index.items() if index["strings"]},
        "local_railgun_symbols": {symbol: sorted(set(paths)) for symbol, paths in local_symbols.items()},
        "recovered_swf_railgun": recovered,
        "xml_railgun_symbols": xml_references,
        "results": results,
    }
    (ROOT / args.output).parent.mkdir(parents=True, exist_ok=True)
    (ROOT / args.output).write_text(json.dumps(output, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")

    lines = [
        "# Fase 4G - Auditoria RailGun",
        "",
        "Los 24 FX se auditaron de forma individual. No se ejecuta ningun SWF y no se declara equivalencia visual.",
        "",
        "## Resumen",
        "",
        "| Clasificacion | FX |",
        "| --- | ---: |",
    ]
    for name in CLASSIFICATION_ORDER:
        lines.append(f"| {name} | {summary[name]} |")
    lines.extend([
        "",
        "`STRUCTURAL_CANDIDATE` significa solo que existe un simbolo base o de otro color con el mismo sufijo; no es una recuperacion.",
        "",
        "## Revisiones ZGame",
        "",
        f"Revisiones escaneadas: {', '.join(sorted(zgame_index))}.",
        "",
        "| Revision | Simbolos RailGun | Clases RailGun | Cadenas RailGun |",
        "| --- | ---: | ---: | ---: |",
    ])
    for revision in sorted(zgame_index):
        index = zgame_index[revision]
        lines.append(f"| {revision} | {len(index['symbols'])} | {len(index['classes'])} | {len(index['strings'])} |")
    lines.extend([
        "",
        "## Bibliotecas locales con simbolos RailGun",
        "",
        "| Simbolo | Archivos |",
        "| --- | --- |",
    ])
    for symbol in sorted(local_symbols):
        lines.append(f"| {symbol} | {', '.join(sorted(set(local_symbols[symbol])))} |")
    lines.extend([
        "",
        "## Detalle de los 24",
        "",
        "| FX | Biblioteca | Base | En biblioteca declarada | Clasificacion | Evidencia |",
        "| --- | --- | --- | --- | --- | --- |",
    ])
    for result in results:
        declared = "si" if result["candidate_in_declared_library"] else "no"
        lines.append(f"| {result['symbol']} | {result['library']} | {result['base_symbol']} | {declared} | {result['classification']} | {'; '.join(result['evidence'])} |")
    (ROOT / args.report).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps(summary))


if __name__ == "__main__":
    main()
