#!/usr/bin/env python3
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

BASELINE = {
    "unit_types": {"count": 1469, "source": "docs/phase1/01-inventario-recursos.md"},
    "buildings": {"count": 115, "source": "docs/phase1/01-inventario-recursos.md"},
    "fx_animations": {"count": 193, "source": "docs/phase4/05-cobertura-visual-final.md"},
    "fonts": {"count": 1356, "source": "docs/phase1/01-inventario-recursos.md"},
    "sounds": {"count": 488, "source": "docs/phase1/01-inventario-recursos.md"},
    "sprites": {"count": 21186, "source": "docs/phase1/01-inventario-recursos.md"},
}


def load(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def main():
    parser = argparse.ArgumentParser(description="Cobertura visual actualizada de Fase 4H")
    parser.add_argument("--extracted", default="recovery/phase4h/extracted/manifest.json")
    parser.add_argument("--railgun", default="recovery/phase4h/railgun/railgun_recovery.json")
    parser.add_argument("--symbols", default="recovery/phase4g/missing_symbols/symbol_resolution.json")
    parser.add_argument("--swfs", default="recovery/phase4g/missing_swf/swf_resolution.json")
    parser.add_argument("--missing", default="docs/phase4/manifests/missing-resource-reconciliation.json")
    parser.add_argument("--output", default="recovery/phase4h/final/coverage_report.json")
    parser.add_argument("--report", default="recovery/phase4h/final/COVERAGE_REPORT.md")
    args = parser.parse_args()

    extracted = load(args.extracted)
    railgun = load(args.railgun)
    symbols = load(args.symbols)
    swfs = load(args.swfs)
    missing = load(args.missing)

    unit_images = 0
    unit_symbols = set()
    sprite_definitions = 0
    classes = 0
    sounds = fonts = 0
    for entry in extracted["entries"]:
        if entry["library"].startswith("Units_") or entry["library"].startswith("Seasons_"):
            for image in entry["images"]:
                unit_symbols.add((entry["library"], image["symbol"]))
        sprite_definitions += entry["sprites"]
        classes += entry["abc_classes"]
        sounds += entry["sounds"]
        fonts += entry["fonts"]
    unit_images = len(unit_symbols)

    categories = {
        "unidades": {
            "baseline": BASELINE["unit_types"],
            "recovered": unit_images,
            "new_symbols": 2,
            "comparable": False,
            "note": "147 imagenes de unidad de 2 bibliotecas; solo 2 simbolos son nuevos respecto a las copias locales. Un tipo de unidad puede requerir varios simbolos, asi que no se calcula porcentaje.",
        },
        "edificios": {
            "baseline": BASELINE["buildings"],
            "recovered": 0,
            "comparable": True,
            "note": "Ningun edificio recuperado en Fase 4H.",
        },
        "efectos": {
            "baseline": BASELINE["fx_animations"],
            "recovered": 0,
            "railgun_missing": railgun["summary"]["STRUCTURAL_CANDIDATE"],
            "comparable": True,
            "note": "Ninguna biblioteca de FX recuperada; 24 RailGun siguen sin equivalencia.",
        },
        "fuentes": {"baseline": BASELINE["fonts"], "recovered": fonts, "comparable": True},
        "sonidos": {"baseline": BASELINE["sounds"], "recovered": sounds, "comparable": True},
        "sprites": {
            "baseline": BASELINE["sprites"],
            "recovered": sprite_definitions,
            "comparable": False,
            "note": "40 definiciones de sprite de Miniseries011; no se renderizan fotogramas.",
        },
        "ui": {
            "baseline": None,
            "recovered": classes,
            "comparable": False,
            "note": "17 clases de Miniseries011 y clases de las bibliotecas de unidades; sin metrica de UI del juego.",
        },
    }
    output = {
        "baseline_note": "Las cifras base pertenecen a inventarios distintos y no se suman.",
        "categories": categories,
        "external_libraries": {
            "total": len(missing["libraries"]),
            "recovered_libraries": 0,
            "referenced_only": 161,
        },
        "missing_references": {
            "swf_2069": swfs["summary"],
            "symbols_77": symbols["summary"],
        },
    }
    (ROOT / args.output).parent.mkdir(parents=True, exist_ok=True)
    (ROOT / args.output).write_text(json.dumps(output, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")

    lines = [
        "# Fase 4H - Cobertura actualizada",
        "",
        "Las cantidades base son de inventarios distintos y no se suman entre si.",
        "",
        "| Categoria | Base | Recuperado | Comparable | Nota |",
        "| --- | ---: | ---: | --- | --- |",
    ]
    for name, data in categories.items():
        baseline = data["baseline"]["count"] if data.get("baseline") else "-"
        lines.append(f"| {name} | {baseline} | {data['recovered']} | {'si' if data['comparable'] else 'no'} | {data.get('note', '')} |")
    lines.extend([
        "",
        "## Referencias ausentes",
        "",
        f"- 2.069 referencias SWF: {swfs['summary']}.",
        f"- 77 simbolos auditados: {symbols['summary']}.",
        f"- 24 RailGun: {railgun['summary']}.",
        "",
        "No se calcula un porcentaje global de cobertura: mezclar unidades, iconos, animaciones y sprites en un solo numero seria enganoso.",
    ])
    (ROOT / args.report).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({"unit_images": unit_images, "sprites": sprite_definitions, "classes": classes}))


if __name__ == "__main__":
    main()
