#!/usr/bin/env python3
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "recovery" / "phase4g"


def load(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def main():
    inventory = load("recovery/phase4g/revisions/revision_inventory.json")
    cdn = load("recovery/cdn/manifest.json")
    extracted = load("recovery/phase4g/extracted/manifest.json")
    railgun = load("recovery/phase4g/railgun/railgun_audit.json")
    symbols = load("recovery/phase4g/missing_symbols/symbol_resolution.json")
    swfs = load("recovery/phase4g/missing_swf/swf_resolution.json")
    reconciliation = load("docs/phase4/manifests/missing-resource-reconciliation.json")
    unexplained = load("recovery/cdn/references/unexplained-95-reconciliation.json")
    index = load("recovery/phase4g/index_recovery/combined-hash-index.json")
    matrix = load("recovery/phase4g/diff/zgame_revision_matrix.json")

    extracted_counts = {"images": 0, "sprites": 0, "sounds": 0, "fonts": 0, "abc_classes": 0}
    for entry in extracted["entries"]:
        extracted_counts["images"] += sum(1 for image in entry["images"] if image["status"] == "extracted")
        extracted_counts["sprites"] += len(entry["sprites"])
        extracted_counts["sounds"] += len(entry["sounds"])
        extracted_counts["fonts"] += len(entry["fonts"])
        extracted_counts["abc_classes"] += len(entry["abc_classes"])

    output = {
        "verified_recovered_zgame": [
            {
                "revision": entry["revision"],
                "sha256": entry["sha256"],
                "md5": entry["md5"],
                "size": entry["size"],
                "file": entry["recovered_file"],
                "source_url": entry["source_url"],
                "classification": entry["classification"],
            }
            for entry in inventory["entries"]
        ],
        "verified_recovered_swf_4f": [
            {
                "sha256": entry["sha256"],
                "size": entry["size"],
                "file": entry["file"],
                "cdn_url": entry["original_url"],
                "logical_name_from_index": (
                    index["entries"].get(entry["original_url"].rsplit("/", 1)[-1].split(".swf")[0], [{}])[0].get("logical_path")
                    if entry["original_url"].endswith(".swf") else None
                ),
            }
            for entry in cdn["entries"] if entry["detected_type"] == "swf"
        ],
        "extracted": extracted_counts,
        "recovered_symbols": {
            "from_4f_png_exact": 19,
            "from_586c_swf": 2,
            "total": 21,
            "remaining_of_610": 610 - 21,
        },
        "recovered_classes": {
            "note": "Las 10 revisiones ZGame son clientes completos historicos, no parches de clases aisladas. No se declara ninguna clase como 'recuperada' para integrar sin revision.",
            "classes_in_29603_absent_in_109338": matrix["revisions"]["29603"]["diff_vs_109338"]["counts"]["classes_added"],
            "classes_in_109338_absent_in_29603": matrix["revisions"]["29603"]["diff_vs_109338"]["counts"]["classes_removed"],
        },
        "recovered_libraries": [],
        "structural_candidates": {
            "railgun": railgun["summary"]["STRUCTURAL_CANDIDATE"],
            "swf": [
                {"file": "recovery/cdn/swf/586c2e8bb0c04ffbe9ffa00c94396075.swf", "match": "Units_Sea.swf", "decoded_images_identical": "105/105"},
                {"file": "recovery/cdn/swf/d8353e1698de6696f9f4baa6a08c2fd9.swf", "match": "Seasons_April.swf", "decoded_images_identical": "24/40"},
                {"file": "recovery/cdn/swf/416f66daae6dffda502ece1e186e9682.swf", "match": "Miniseries011_Main", "decoded_images_identical": "sin contraparte local"},
            ],
        },
        "still_missing": {
            "swf_references": swfs["total"],
            "swf_reference_classification": swfs["summary"],
            "symbols": symbols["summary"],
            "railgun": railgun["summary"],
            "unexplained_95": unexplained["summary"],
            "libraries": len(reconciliation["libraries"]),
        },
        "proposals": [
            {
                "name": "Unit_Sea_AntiShip_Gold_Sparkles_NW_Anim.png y Unit_Sea_AntiShip_Gold_Sparkles_SE_Anim.png",
                "origin": "empire.static.zgncdn.com/assets/hashed/586c2e8bb0c04ffbe9ffa00c94396075.swf",
                "revision": "hash index 28396/28513 lo identifica como Units_Sea.swf",
                "hash": "9c75904bbc3872e4c68540b0740c7fdccf7607e3d341ff95ea23045b86c2ee8c",
                "symbol_id": "pendiente de mapear con SymbolClass del SWF recuperado",
                "dependencies": "Units_Sea.swf (misma biblioteca documentada); 105/105 imagenes compartidas identicas",
                "compatibility": "Alta a nivel de simbolo; requiere verificar ids y no reemplazar el SWF completo",
                "completes": "2 de las 610 referencias de simbolo ausentes",
                "decision": "PROPUESTA: extraer solo los 2 simbolos y validar antes de integrar",
            },
            {
                "name": "19 iconos PNG exactos",
                "origin": "URLs hasheadas de empire-zc/empire.static recuperadas en Fase 4F",
                "revision": "varias (2012-2014)",
                "hash": "MD5 verificado contra el nombre de la URL",
                "symbol_id": "el nombre logico coincide con el simbolo ausente",
                "dependencies": "bibliotecas declaradas en la reconciliacion de Fase 4E",
                "compatibility": "Exacta por contenido MD5; requiere insertar en el SWF contenedor correcto",
                "completes": "19 de las 610 referencias de simbolo ausentes",
                "decision": "PROPUESTA: integrar solo tras reconstruir el contenedor y comparar",
            },
            {
                "name": "Miniseries011_Main (pantalla UI)",
                "origin": "empire-zc.static.zgncdn.com/assets/hashed/416f66daae6dffda502ece1e186e9682.swf",
                "revision": "sin fecha documentada",
                "hash": "da150a693e5995a096fbb2943a876e8a7cf43057528545b5631ff38678e33f0f",
                "symbol_id": "17 clases ABC; 40 DefineSprite; paquete Miniseries011_Main_fla",
                "dependencies": "fl.controls, fl.containers, fl.managers",
                "compatibility": "Desconocida: no hay Miniseries011 en el repositorio",
                "completes": "Ninguna referencia ausente del catalogo actual",
                "decision": "REFERENCIA: conservar, no integrar",
            },
            {
                "name": "10 revisiones ZGame",
                "origin": "empires-revision-history",
                "revision": "29603, 30308, 38706, 61388, 74261, 78038, 78846, 95596, 96081, 96723",
                "hash": "ver SHA-256 en revision_inventory.json",
                "symbol_id": "no aplica",
                "dependencies": "cliente completo; no es una biblioteca",
                "compatibility": "Son versiones anteriores a 109338; no sustituyen al cliente actual",
                "completes": "Ninguna referencia ausente; sirven para analisis historico",
                "decision": "REFERENCIA: no integrar",
            },
        ],
    }
    destination = BASE / "final" / "reconstruction_comparison.json"
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(output, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(destination.relative_to(ROOT), "extraidos", extracted_counts)


if __name__ == "__main__":
    main()
