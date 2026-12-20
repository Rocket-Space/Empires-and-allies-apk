#!/usr/bin/env python3
import argparse
import collections
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

NAME_RULES = [
    ("Sonidos", ("sound", "audio", "music")),
    ("Fuentes", ("font",)),
    ("Armas", ("weapon", "railgun", "projectile", "missile", "torpedo")),
    ("FX", ("_fx", "fx_", "explosion", "impact", "muzzle")),
    ("Edificios", ("building", "bldg", "buildables", "structures")),
    ("Unidades", ("units", "unit_", "villain", "boss")),
    ("Vehículos", ("vehicle", "aircraft", "plane", "heli")),
    ("Terrenos", ("terrain", "ground", "tile")),
    ("Miniseries", ("miniseries", "megaseries")),
    ("Misiones", ("quest", "mission", "campaign", "contract")),
    ("Eventos", ("season", "event", "holiday", "dailyquest")),
    ("Decoraciones", ("deco", "decoration", "gift", "cosmetic", "power")),
    ("UI", ("ui", "screen", "dialog", "popup", "hud", "icon", "button", "panel", "menu")),
]

SYMBOL_RULES = [
    ("Armas", ("railgun", "weapon_fx", "projectile")),
    ("FX", ("explosion", "impact_fx", "muzzle")),
    ("Misiones", ("quest_",)),
    ("Edificios", ("bldg_",)),
    ("Unidades", ("unit_",)),
    ("Terrenos", ("terrain_", "tile_")),
    ("Animaciones", ("_anim",)),
]

PRIORITY_BY_CATEGORY = {
    "Unidades": "P0",
    "Edificios": "P0",
    "Vehículos": "P0",
    "Armas": "P0",
    "FX": "P0",
    "Animaciones": "P0",
    "Terrenos": "P0",
    "UI": "P1",
    "Eventos": "P1",
    "Miniseries": "P1",
    "Misiones": "P1",
    "Sonidos": "P1",
    "Decoraciones": "P2",
    "Fuentes": "P2",
}


def classify(library, symbols):
    name = library.lower()
    for category, tokens in NAME_RULES:
        for token in tokens:
            if token in name:
                return category, f"nombre contiene '{token}'"
    text = " ".join(symbols).lower()
    for category, tokens in SYMBOL_RULES:
        for token in tokens:
            if token in text:
                return category, f"simbolos contienen '{token}'"
    return "Desconocido", "sin evidencia en nombre ni simbolos"


def main():
    parser = argparse.ArgumentParser(description="Clasificacion y prioridad de las 161 bibliotecas externas")
    parser.add_argument("--missing", default="docs/phase4/manifests/missing-resource-reconciliation.json")
    parser.add_argument("--catalog", default="recovery/phase4h/catalog/library_catalog.json")
    parser.add_argument("--output", default="recovery/phase4h/catalog/library_priorities.json")
    parser.add_argument("--report", default="recovery/phase4h/catalog/LIBRARY_PRIORITIES.md")
    args = parser.parse_args()

    missing = json.loads((ROOT / args.missing).read_text(encoding="utf-8"))
    catalog = json.loads((ROOT / args.catalog).read_text(encoding="utf-8"))
    references = [entry for entry in missing["references"] if any("missing_swf" in source for source in entry["sources"])]
    grouped = collections.defaultdict(list)
    for reference in references:
        grouped[reference["swf"]].append(reference)

    libraries = {}
    for library, items in sorted(grouped.items()):
        symbols = sorted({item["symbol"] for item in items})
        category, reason = classify(library, symbols)
        priority = PRIORITY_BY_CATEGORY.get(category)
        if priority is None:
            priority = "P1" if len(items) >= 20 else "P2"
        summary = catalog["library_summary"].get(library, {})
        evidence = [
            f"{len(items)} referencias en el conjunto de 2.069",
            reason,
        ]
        if summary:
            evidence.append(f"{summary['hashes']} hashes en el indice hash:ruta")
            evidence.append("estado: " + ", ".join(f"{key}:{value}" for key, value in sorted(summary["statuses"].items())))
            if summary["zgame_revisions_mentioning"]:
                evidence.append("mencionada por ZGame: " + ", ".join(summary["zgame_revisions_mentioning"]))
        libraries[library] = {
            "category": category,
            "priority": priority,
            "references": len(items),
            "unique_symbols": len(symbols),
            "symbol_samples": symbols[:10],
            "index_hashes": summary.get("hashes", 0),
            "index_statuses": summary.get("statuses", {}),
            "zgame_revisions_mentioning": summary.get("zgame_revisions_mentioning", []),
            "evidence": evidence,
            "confidence": "media" if category != "Desconocido" else "baja",
            "recovered": False,
        }
    output = {
        "total_libraries": len(libraries),
        "categories": dict(collections.Counter(entry["category"] for entry in libraries.values())),
        "priorities": dict(collections.Counter(entry["priority"] for entry in libraries.values())),
        "libraries": libraries,
    }
    destination = ROOT / args.output
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(output, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")

    lines = [
        "# Fase 4H - Prioridades de las 161 bibliotecas",
        "",
        "Clasificacion heuristica basada en el nombre de la biblioteca y en los simbolos que declara el cliente.",
        "No se ha inspeccionado el contenido de ninguna de estas bibliotecas porque no se ha recuperado ninguna.",
        "",
        "## Totales",
        "",
        "| Categoria | Bibliotecas |",
        "| --- | ---: |",
    ]
    for category, count in sorted(output["categories"].items(), key=lambda item: -item[1]):
        lines.append(f"| {category} | {count} |")
    lines.extend(["", "| Prioridad | Bibliotecas |", "| --- | ---: |"])
    for priority, count in sorted(output["priorities"].items()):
        lines.append(f"| {priority} | {count} |")
    lines.extend([
        "",
        "## Detalle",
        "",
        "| Biblioteca | Categoria | Prioridad | Referencias | Simbolos unicos | Evidencia |",
        "| --- | --- | --- | ---: | ---: | --- |",
    ])
    for library, entry in sorted(libraries.items(), key=lambda item: (item[1]["priority"], -item[1]["references"])):
        lines.append(f"| {library} | {entry['category']} | {entry['priority']} | {entry['references']} | {entry['unique_symbols']} | {'; '.join(entry['evidence'][:2])} |")
    lines.extend([
        "",
        "## Reglas aplicadas",
        "",
        "- P0: unidades, edificios, vehiculos, armas, FX, animaciones principales y terrenos.",
        "- P1: UI, pantallas, eventos, miniseries, misiones y sonidos.",
        "- P2: decoraciones, fuentes, cosmeticos y desconocidos con pocas referencias.",
        "- Una biblioteca desconocida con 20 o mas referencias sube a P1; el resto queda en P2.",
        "- `recovered` es false en las 161: no se ha recuperado ningun archivo de biblioteca.",
    ])
    (ROOT / args.report).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({"libraries": len(libraries), "categories": output["categories"], "priorities": output["priorities"]}))


if __name__ == "__main__":
    main()
