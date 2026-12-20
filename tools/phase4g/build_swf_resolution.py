#!/usr/bin/env python3
import argparse
import json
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


def zgame_strings():
    result = {}
    for revision, path in zgame_paths().items():
        if not path.exists():
            continue
        swf = read_swf(path)
        strings = set()
        for tag in swf.tags:
            if tag.code == 82:
                strings.update(parse_abc(tag.payload)["strings"])
        result[revision] = strings
    return result


def main():
    parser = argparse.ArgumentParser(description="Inventario actualizado de las 2.069 referencias SWF ausentes")
    parser.add_argument("--missing", default="docs/phase4/manifests/missing-resource-reconciliation.json")
    parser.add_argument("--matrix", default="recovery/phase4g/diff/zgame_revision_matrix.json")
    parser.add_argument("--png-candidates", default="recovery/cdn/references/candidates-missing-symbols.json")
    parser.add_argument("--symbols-4f", default="recovery/cdn/references/unexplained-95-reconciliation.json")
    parser.add_argument("--output", default="recovery/phase4g/missing_swf/swf_resolution.json")
    parser.add_argument("--report", default="recovery/phase4g/missing_swf/SWF_REPORT.md")
    args = parser.parse_args()

    missing = json.loads((ROOT / args.missing).read_text(encoding="utf-8"))
    references = [entry for entry in missing["references"] if any("missing_swf" in source for source in entry["sources"])]

    matrix = json.loads((ROOT / args.matrix).read_text(encoding="utf-8"))
    strings_by_revision = zgame_strings()
    blobs = {revision: "\n".join(sorted(strings)) for revision, strings in strings_by_revision.items()}
    external = {}
    for revision, blob in blobs.items():
        for library in missing["libraries"]:
            stem = library[:-4] if library.lower().endswith(".swf") else library
            if library in blob or stem in blob:
                external.setdefault(library, set()).add(revision)

    png_candidates = json.loads((ROOT / args.png_candidates).read_text(encoding="utf-8"))
    recovered_resources = {}
    for match in png_candidates["matches"]:
        recovered_resources[(match["missing_swf"], match["missing_symbol"])] = {
            "kind": "png",
            "md5": match["md5"],
            "logical_path": match["logical_path"],
        }
    symbols_4f = json.loads((ROOT / args.symbols_4f).read_text(encoding="utf-8"))
    for entry in symbols_4f["entries"]:
        if entry["status"] == "FOUND_IN_RECOVERED_SWF":
            recovered_resources[(entry["swf"], entry["symbol"])] = {
                "kind": "swf-symbol",
                "files": entry["recovered_matches"],
            }

    recovered_libraries = {"Units_Sea.swf", "Seasons_April.swf", "Miniseries011_Main.swf"}
    entries = []
    summary = {"RECOVERED_LIBRARY": 0, "RECOVERED_RESOURCE": 0, "REFERENCED_ONLY": 0, "DUPLICATE": 0, "STRUCTURAL_CANDIDATE": 0, "UNRESOLVED": 0}
    for reference in references:
        library = reference["swf"]
        key = (library, reference["symbol"])
        revisions = sorted(external.get(library, []))
        resource = recovered_resources.get(key)
        if library in recovered_libraries and resource:
            classification = "RECOVERED_LIBRARY"
        elif resource:
            classification = "RECOVERED_RESOURCE"
        elif revisions:
            classification = "REFERENCED_ONLY"
        elif library in recovered_libraries:
            classification = "STRUCTURAL_CANDIDATE"
        else:
            classification = "UNRESOLVED"
        summary[classification] += 1
        entries.append({
            "swf": library,
            "symbol": reference["symbol"],
            "sources": reference["sources"],
            "primary_4e": reference["primary"],
            "zgame_revisions_referencing": revisions,
            "recovered_resource": resource,
            "classification": classification,
        })

    output = {
        "total": len(entries),
        "summary": summary,
        "zgame_revisions": sorted(matrix["revisions"]),
        "entries": entries,
    }
    destination = ROOT / args.output
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(output, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")

    lines = [
        "# Fase 4G - Las 2.069 referencias SWF ausentes",
        "",
        "Se cruzan las referencias de Fase 1 con las 10 revisiones ZGame recuperadas, la matriz de diferencias, los tres SWF de Fase 4F y los recursos PNG recuperados.",
        "",
        "## Resumen",
        "",
        "| Clasificacion | Referencias |",
        "| --- | ---: |",
    ]
    for name in ("RECOVERED_LIBRARY", "RECOVERED_RESOURCE", "REFERENCED_ONLY", "DUPLICATE", "STRUCTURAL_CANDIDATE", "UNRESOLVED"):
        lines.append(f"| {name} | {summary[name]} |")
    lines.extend([
        "",
        "`REFERENCED_ONLY` no es una recuperacion: la biblioteca aparece en el cliente o en un XML, pero el archivo SWF no existe en el conjunto recuperado.",
        "Ninguna revision ZGame contiene arte de bibliotecas externas; son el cliente principal.",
        "Ninguna de las 2.069 tiene una biblioteca mencionada por ZGame. Las 312 referencias `EXTERNAL_LIBRARY_REFERENCED` de Fase 4E pertenecen a otras entradas del conjunto de 2.679, no a estas 2.069.",
        "Los 19 PNG y los 2 simbolos SWF recuperados resuelven referencias del conjunto de 610 simbolos, no de las 2.069.",
        "",
        "## Bibliotecas con mas referencias",
        "",
        "| Biblioteca | Referencias | Revisiones ZGame que la mencionan |",
        "| --- | ---: | --- |",
    ])
    by_library = {}
    for entry in entries:
        record = by_library.setdefault(entry["swf"], {"count": 0, "revisions": set()})
        record["count"] += 1
        record["revisions"].update(entry["zgame_revisions_referencing"])
    for library, record in sorted(by_library.items(), key=lambda item: -item[1]["count"])[:25]:
        lines.append(f"| {library} | {record['count']} | {', '.join(sorted(record['revisions'])) or '-'} |")
    lines.extend([
        "",
        "## Recursos recuperados",
        "",
        "| Biblioteca | Simbolo | Tipo | Evidencia |",
        "| --- | --- | --- | --- |",
    ])
    for entry in entries:
        if entry["classification"] == "RECOVERED_RESOURCE":
            resource = entry["recovered_resource"]
            evidence = resource.get("md5") or ", ".join(resource.get("files", []))
            lines.append(f"| {entry['swf']} | {entry['symbol']} | {resource['kind']} | {evidence} |")
    (ROOT / args.report).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps(summary))


if __name__ == "__main__":
    main()
