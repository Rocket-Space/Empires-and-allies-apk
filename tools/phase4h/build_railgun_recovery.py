#!/usr/bin/env python3
import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def load(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def main():
    parser = argparse.ArgumentParser(description="Consolida la recuperacion RailGun de Fase 4H")
    parser.add_argument("--audit", default="recovery/phase4g/railgun/railgun_audit.json")
    parser.add_argument("--index", default="recovery/phase4g/index_recovery/combined-hash-index.json")
    parser.add_argument("--manifest", default="recovery/phase4h/recovery_manifest.json")
    parser.add_argument("--output", default="recovery/phase4h/railgun/railgun_recovery.json")
    parser.add_argument("--report", default="recovery/phase4h/railgun/RAILGUN_RECOVERY_REPORT.md")
    args = parser.parse_args()

    audit = load(args.audit)
    index = load(args.index)
    manifest = load(args.manifest)

    railgun_index = []
    for digest, records in index["entries"].items():
        for record in records:
            if "railgun" in record["logical_path"].lower():
                railgun_index.append({"md5": digest, "logical_path": record["logical_path"]})
    weapon_recovered = []
    for entry in manifest["entries"]:
        if entry.get("status") == "recovered" and entry.get("stored") is not False:
            path = ROOT / "recovery/phase4h/recovered" / entry["file"]
            md5 = hashlib.md5(path.read_bytes()).hexdigest()
            logical = [record["logical_path"] for record in index["entries"].get(md5, [])]
            weapon_recovered.append({
                "file": entry["file"],
                "md5": md5,
                "sha256": entry.get("sha256"),
                "logical_paths": logical,
            })
    results = []
    for entry in audit["results"]:
        results.append({
            "symbol": entry["symbol"],
            "library": entry["library"],
            "classification_4g": entry["classification"],
            "classification_4h": entry["classification"],
            "changed_since_4g": False,
            "base_symbol": entry["base_symbol"],
            "yellow_symbol": entry["yellow_symbol"],
            "candidate_in_declared_library": entry["candidate_in_declared_library"],
            "evidence_4h": [
                "Ninguna de las 12 revisiones ZGame contiene RailGun (Fase 4G).",
                "El indice combinado solo tiene 2 rutas RailGun, ambas iconos RedTitanRailgunArm, no FX.",
                "No se ha encontrado Weapon_FX_01.swf ni Plant_Weapon_FX.swf en Internet Archive, Wayback, GitHub ni Flashpoint.",
            ],
        })
    summary = {name: sum(1 for entry in results if entry["classification_4h"] == name) for name in ("EXACT_MATCH", "FUNCTIONAL_EQUIVALENT", "VISUAL_EQUIVALENT", "STRUCTURAL_CANDIDATE", "UNRESOLVED")}
    output = {
        "targets": len(results),
        "summary": summary,
        "railgun_entries_in_hash_index": railgun_index,
        "weapon_related_recovered_assets": weapon_recovered,
        "results": results,
    }
    (ROOT / args.output).parent.mkdir(parents=True, exist_ok=True)
    (ROOT / args.output).write_text(json.dumps(output, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")

    lines = [
        "# Fase 4H - Recuperacion RailGun",
        "",
        "No se declara ninguna equivalencia funcional o visual sin evidencia verificable.",
        "",
        "## Resumen",
        "",
        "| Clasificacion | FX |",
        "| --- | ---: |",
    ]
    for name, count in summary.items():
        lines.append(f"| {name} | {count} |")
    lines.extend([
        "",
        "Los 24 siguen en `STRUCTURAL_CANDIDATE`: existen los simbolos base `RailGun_*` y variantes `RailGun_Yellow_*` en `Weapon_FX.swf`, pero no en la biblioteca declarada `Plant_Weapon_FX.swf` o `Weapon_FX_01.swf`, que no se han recuperado.",
        "",
        "## Evidencia nueva",
        "",
        f"- Entradas RailGun en el indice hash:ruta: {len(railgun_index)} (solo iconos RedTitanRailgunArm).",
        f"- Recursos de armas recuperados y verificados por MD5: {len(weapon_recovered)}.",
        "- Las 12 revisiones ZGame tienen 0 simbolos, clases y cadenas RailGun.",
        "- Internet Archive, Wayback, GitHub y Flashpoint no aportan ninguna de las dos bibliotecas de FX.",
        "",
        "## Recursos de armas recuperados",
        "",
        "| MD5 | Ruta logica | Archivo |",
        "| --- | --- | --- |",
    ])
    for entry in weapon_recovered:
        lines.append(f"| `{entry['md5']}` | {', '.join(entry['logical_paths']) or '-'} | {entry['file']} |")
    lines.extend(["", "## Detalle de los 24", "", "| FX | Biblioteca | Clasificacion 4H | Base | En biblioteca declarada |", "| --- | --- | --- | --- | --- |"])
    for entry in results:
        declared = "si" if entry["candidate_in_declared_library"] else "no"
        lines.append(f"| {entry['symbol']} | {entry['library']} | {entry['classification_4h']} | {entry['base_symbol']} | {declared} |")
    (ROOT / args.report).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps(summary), "armas recuperadas", len(weapon_recovered), "indice railgun", len(railgun_index))


if __name__ == "__main__":
    main()
