#!/usr/bin/env python3
import argparse
import collections
import glob
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HASH_INDEX = re.compile(r"^([0-9a-f]{32}):(.+)$")


def collect(patterns):
    files = []
    for pattern in patterns:
        files.extend(sorted(glob.glob(pattern, recursive=True)))
    return sorted(set(files))


def main():
    parser = argparse.ArgumentParser(description="Indice combinado hash:ruta de los XML historicos")
    parser.add_argument("--xml", nargs="+", default=[
        "assets/**/*.xml",
        "mods/**/*.xml",
        "/data/data/com.termux/files/usr/tmp/opencode/phase4f-src/empires-revision-history/assets/**/*.xml",
    ])
    parser.add_argument("--archived", default="recovery/cdn/references/archived-hashed-vs-local.json")
    parser.add_argument("--output", default="recovery/phase4g/index_recovery/combined-hash-index.json")
    parser.add_argument("--report", default="recovery/phase4g/index_recovery/INDEX_REPORT.md")
    args = parser.parse_args()

    files = collect(args.xml)
    index = collections.defaultdict(lambda: collections.defaultdict(list))
    lines = 0
    for name in files:
        path = Path(name)
        try:
            handle = path.open(encoding="utf-8", errors="replace")
        except OSError:
            continue
        with handle:
            for line in handle:
                match = HASH_INDEX.match(line.strip())
                if not match:
                    continue
                lines += 1
                digest, logical = match.groups()
                index[digest][logical].append(path.as_posix())
    file_positions = {path: position for position, path in enumerate(files)}
    output = {
        "xml_files": files,
        "hash_lines": lines,
        "unique_hashes": len(index),
        "unique_logical_paths": len({logical for entry in index.values() for logical in entry}),
        "entries": {
            digest: [
                {"logical_path": logical, "source_indices": sorted({file_positions[source] for source in sources})}
                for logical, sources in sorted(paths.items())
            ]
            for digest, paths in sorted(index.items())
        },
    }
    destination = ROOT / args.output
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(output, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")

    archived = json.loads((ROOT / args.archived).read_text(encoding="utf-8"))["archived"]
    covered = [digest for digest in archived if digest in index]
    manifest = json.loads((ROOT / "recovery/cdn/manifest.json").read_text(encoding="utf-8"))
    recovered_swf = {
        entry["original_url"].rsplit("/", 1)[-1].split(".swf")[0]: index.get(entry["original_url"].rsplit("/", 1)[-1].split(".swf")[0], {})
        for entry in manifest["entries"]
        if entry["detected_type"] == "swf"
    }

    lines_out = [
        "# Fase 4G - Recuperacion de indices historicos",
        "",
        f"XML escaneados: {len(files)}. Lineas `hash:ruta`: {lines}. Hashes unicos: {len(index)}. Rutas logicas unicas: {output['unique_logical_paths']}.",
        "",
        "Fuentes: XML locales de `assets/` y `mods/`, mas los XML del clon de `empires-revision-history` (commit `65e3255157d9b24040c1af5f216d05ce994f8890`).",
        "",
        "## Cobertura de las URL hasheadas de Wayback",
        "",
        f"- URL hasheadas indexadas: {len(archived)}.",
        f"- Con nombre logico en el indice combinado: {len(covered)}.",
        f"- Sin nombre logico: {len(archived) - len(covered)}.",
        "",
        "## SWF recuperados en Fase 4F",
        "",
        "| MD5 | Nombre logico en el indice |",
        "| --- | --- |",
    ]
    for digest, paths in recovered_swf.items():
        logical = ", ".join(sorted(paths)) if paths else "no documentado"
        lines_out.append(f"| `{digest}` | {logical} |")
    lines_out.extend([
        "",
        "## Lo que no existe",
        "",
        "- No hay indice publico que relacione los nombres de bibliotecas externas ausentes con hashes, salvo las entradas parciales de los XML.",
        "- No hay capturas Wayback de `Weapon_FX_01.swf`, `Plant_Weapon_FX.swf`, `Units_Moon_*`, `Units_Sea_03.swf` ni `Seasons_*` de 2012-2013.",
        "- No hay capturas de `ZGame*.swf` en los hosts `zgncdn.com`.",
        "- El CDN ya no responde y no se repiten consultas NXDOMAIN.",
        "",
        "## Indice de los 3 SWF del CDN",
        "",
        "Solo `586c2e8b` aparece en el indice combinado, como `assets/game/units/Units_Sea.swf` en las revisiones 28396 y 28513. Los otros dos no aparecen en ningun XML.",
    ])
    (ROOT / args.report).write_text("\n".join(lines_out) + "\n", encoding="utf-8")
    print(f"{args.output}: {len(index)} hashes, {len(covered)}/{len(archived)} archivados con nombre")


if __name__ == "__main__":
    main()
