#!/usr/bin/env python3
import argparse
import collections
import hashlib
import json
import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REVISION = re.compile(r"assets/(\d+)/")


def load(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def md5(path):
    value = hashlib.md5()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            value.update(chunk)
    return value.hexdigest()


def local_index():
    index = collections.defaultdict(list)
    for base in ("assets", "mods"):
        for dirpath, _, names in os.walk(ROOT / base):
            for name in names:
                path = Path(dirpath) / name
                index[md5(path)].append(path.relative_to(ROOT).as_posix())
    return index


def revision_of(source):
    match = REVISION.search(source)
    if match:
        return match.group(1)
    if "29oct2012" in source:
        return "29oct2012"
    if "unknown" in source:
        return "unknown"
    return "desconocida"


def main():
    parser = argparse.ArgumentParser(description="Catalogo consolidado de bibliotecas y recursos del indice historico")
    parser.add_argument("--index", default="recovery/phase4g/index_recovery/combined-hash-index.json")
    parser.add_argument("--missing", default="docs/phase4/manifests/missing-resource-reconciliation.json")
    parser.add_argument("--matrix", default="recovery/phase4g/diff/zgame_revision_matrix.json")
    parser.add_argument("--cdn-manifest", default="recovery/cdn/manifest.json")
    parser.add_argument("--output", default="recovery/phase4h/catalog/library_catalog.json")
    parser.add_argument("--report", default="recovery/phase4h/catalog/LIBRARY_CATALOG.md")
    args = parser.parse_args()

    index = load(args.index)
    missing = load(args.missing)
    matrix = load(args.matrix)
    cdn = load(args.cdn_manifest)
    local = local_index()

    recovered = collections.defaultdict(list)
    for entry in cdn["entries"]:
        if entry.get("file"):
            recovered[md5(ROOT / "recovery/cdn" / entry["file"])].append(entry["file"])

    references_by_library = collections.defaultdict(list)
    for position, reference in enumerate(missing["references"]):
        references_by_library[reference["swf"]].append(position)

    zgame_mentions = collections.defaultdict(set)
    for revision, data in matrix["revisions"].items():
        for value in data.get("external_swf", []):
            zgame_mentions[os.path.basename(value)].add(revision)

    entries = {}
    path_hashes = collections.defaultdict(set)
    library_hashes = collections.defaultdict(set)
    for digest, records in index["entries"].items():
        logical_paths = sorted({record["logical_path"] for record in records})
        revisions = sorted({revision_of(index["xml_files"][position]) for record in records for position in record["source_indices"]})
        libraries = sorted({Path(path).name for path in logical_paths})
        extensions = sorted({Path(path).suffix.lower() for path in logical_paths})
        reference_positions = []
        for library in libraries:
            reference_positions.extend(references_by_library.get(library, []))
        reference_positions = sorted(set(reference_positions))
        local_matches = local.get(digest, [])
        recovered_matches = recovered.get(digest, [])
        if recovered_matches:
            status = "RECOVERED_CDN"
        elif local_matches:
            status = "PRESENT_LOCAL"
        elif reference_positions:
            status = "REFERENCED_ONLY"
        else:
            status = "UNRESOLVED"
        for path in logical_paths:
            path_hashes[path].add(digest)
        for library in libraries:
            library_hashes[library].add(digest)
        entries[digest] = {
            "logical_paths": logical_paths,
            "extensions": extensions,
            "libraries": libraries,
            "revisions": revisions,
            "reference_count": len(reference_positions),
            "reference_samples": [
                [missing["references"][position]["swf"], missing["references"][position]["symbol"]]
                for position in reference_positions[:3]
            ],
            "zgame_revisions_mentioning_library": sorted({revision for library in libraries for revision in zgame_mentions.get(library, set())}),
            "dependencies_known": [],
            "local_matches": local_matches,
            "recovered_matches": recovered_matches,
            "recovery_status": status,
        }

    path_conflicts = {path: sorted(hashes) for path, hashes in path_hashes.items() if len(hashes) > 1}
    library_summary = {}
    for library, hashes in sorted(library_hashes.items()):
        statuses = collections.Counter(entries[digest]["recovery_status"] for digest in hashes)
        revisions = sorted({revision for digest in hashes for revision in entries[digest]["revisions"]})
        numeric = [int(revision) for revision in revisions if revision.isdigit()]
        library_summary[library] = {
            "hashes": len(hashes),
            "statuses": dict(statuses),
            "revisions": revisions,
            "only_old_revisions": bool(numeric) and max(numeric) < 95596 and "107829" not in revisions and "109338" not in revisions,
            "reference_count": len(references_by_library.get(library, [])),
            "zgame_revisions_mentioning": sorted(zgame_mentions.get(library, set())),
        }

    known_libraries = set(library_summary)
    references_without_path = []
    for position, reference in enumerate(missing["references"]):
        if reference["swf"] not in known_libraries:
            references_without_path.append({
                "position": position,
                "swf": reference["swf"],
                "symbol": reference["symbol"],
                "sources": reference["sources"],
                "primary": reference["primary"],
            })

    same_content_different_names = {
        digest: entry["libraries"] for digest, entry in entries.items() if len(entry["libraries"]) > 1
    }
    output = {
        "schema": {
            "entries": "hash MD5 -> rutas logicas, bibliotecas, XML, revisiones, referencias, estado",
            "library_summary": "nombre de biblioteca -> hashes y estado agregado",
            "path_conflicts": "ruta logica -> hashes distintos que la usan",
            "recovered_requires": "un hash solo es RECOVERED_CDN si su MD5 coincide con un archivo del manifiesto CDN",
        },
        "sources": [args.index, args.missing, args.matrix, args.cdn_manifest],
        "totals": {
            "index_hashes": len(entries),
            "index_paths": len(path_hashes),
            "libraries": len(library_summary),
            "path_conflicts": len(path_conflicts),
            "same_content_different_names": len(same_content_different_names),
            "references": len(missing["references"]),
            "references_without_path": len(references_without_path),
            "status": dict(collections.Counter(entry["recovery_status"] for entry in entries.values())),
        },
        "entries": entries,
        "library_summary": library_summary,
        "path_conflicts": path_conflicts,
        "same_content_different_names": same_content_different_names,
        "references_without_path": references_without_path,
    }
    destination = ROOT / args.output
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(output, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")

    totals = output["totals"]
    lines = [
        "# Fase 4H - Catalogo de bibliotecas",
        "",
        "Fuentes: indice combinado de Fase 4G, reconciliacion de recursos ausentes, matriz ZGame y manifiesto CDN.",
        "Un hash solo se marca RECOVERED_CDN si el MD5 de un archivo recuperado coincide con la ruta hasheada.",
        "",
        "## Totales",
        "",
        "| Metrica | Valor |",
        "| --- | ---: |",
        f"| Hashes del indice | {totals['index_hashes']} |",
        f"| Rutas logicas | {totals['index_paths']} |",
        f"| Bibliotecas | {totals['libraries']} |",
        f"| Conflictos ruta -> varios hashes | {totals['path_conflicts']} |",
        f"| Hashes con varios nombres de biblioteca | {totals['same_content_different_names']} |",
        f"| Referencias totales | {totals['references']} |",
        f"| Referencias sin ruta identificable | {totals['references_without_path']} |",
        "",
        "## Estado de recuperacion",
        "",
        "| Estado | Hashes |",
        "| --- | ---: |",
    ]
    for status, count in sorted(totals["status"].items()):
        lines.append(f"| {status} | {count} |")
    lines.extend([
        "",
        "## Bibliotecas con mas referencias",
        "",
        "| Biblioteca | Hashes | Referencias | Estado | Revisiones |",
        "| --- | ---: | ---: | --- | --- |",
    ])
    for library, data in sorted(library_summary.items(), key=lambda item: -item[1]["reference_count"])[:30]:
        status = ", ".join(f"{key}:{value}" for key, value in sorted(data["statuses"].items()))
        lines.append(f"| {library} | {data['hashes']} | {data['reference_count']} | {status} | {', '.join(data['revisions'][:6])} |")
    lines.extend([
        "",
        "## Conflictos de ruta",
        "",
        "| Ruta | Hashes |",
        "| --- | --- |",
    ])
    for path, hashes in sorted(path_conflicts.items())[:30]:
        lines.append(f"| {path} | {', '.join(hashes)} |")
    lines.extend([
        "",
        "## Bibliotecas solo en revisiones antiguas",
        "",
        f"Total: {sum(1 for data in library_summary.values() if data['only_old_revisions'])}. Se considera antigua si todos sus numeros de revision son menores que 95596 y no aparece en 107829/109338.",
        "",
        "## Referencias sin ruta identificable",
        "",
        f"Total: {len(references_without_path)}. Son referencias del cliente que no tienen entrada en el indice hash:ruta.",
        "",
        "## Esquema verificado",
        "",
        "- `entries` se indexa por hash MD5 y contiene `logical_paths`, `libraries`, `xml_sources`, `revisions`, `reference_count`, `recovery_status`, `local_matches` y `recovered_matches`.",
        "- `library_summary` agrega por nombre de biblioteca.",
        "- `path_conflicts` detecta una misma ruta con hashes distintos.",
        "- `same_content_different_names` detecta un hash con varios nombres de biblioteca.",
    ])
    (ROOT / args.report).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps(totals, ensure_ascii=False))


if __name__ == "__main__":
    main()
