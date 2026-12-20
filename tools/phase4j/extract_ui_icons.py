#!/usr/bin/env python3
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "extract"))

from swf import read_swf  # noqa: E402
from symbols import export_symbol  # noqa: E402

UI_SYMBOLS = {
    "assets/sol_assets_octdict/assets/game/quests/Quests_Icons_0.swf": [
        ("Scarlett01_96.png", "tutorial", "retrato de Scarlett"),
        ("ScarlettWithClickMeSign_96.png", "tutorial", "Scarlett con senal de clic"),
        ("ClipBoard_60.png", "missions", "boton de misiones"),
        ("ComandoQuestIcon_01_96.png", "missions", "icono de mision"),
        ("BagOfCoins_01_96.png", "collect", "boton de recoleccion"),
        ("CoinsHouse_96.png", "production", "produccion de monedas"),
        ("ConstructHouse_60.png", "build", "construir casa"),
        ("ConstructMine_60.png", "build", "construir mina"),
        ("ConstructLumber_60.png", "build", "construir aserradero"),
        ("ConstructStone_60.png", "build", "construir cantera"),
        ("BuildGroundUnits01_96.png", "train", "entrenar unidades terrestres"),
        ("BuildSeaUnits01_96.png", "train", "entrenar unidades navales"),
        ("BuildAirUnits01_96.png", "train", "entrenar unidades aereas"),
        ("DefenseForceUpgrade_96.png", "upgrade", "mejorar edificio"),
        ("CrateQuestionM_96.png", "info", "informacion"),
        ("Store_60.png", "store", "abrir tienda"),
        ("ClearTree_60.png", "remove", "remover arbol"),
        ("ClearRock_60.png", "remove", "remover roca"),
    ],
    "assets/sol_assets_octdict/assets/game/GeneralAssetGroup_UI.swf": [
        ("Arrow_01.png", "tutorial", "flecha del tutorial"),
        ("Market_48.png", "store", "mercado"),
        ("icon_level.png", "ui", "nivel"),
        ("icon_energy.png", "ui", "energia"),
    ],
    "assets/sol_assets_octdict/assets/game/quests/DailyQuestAssets.swf": [
        ("ScarlettNative.png", "tutorial", "retrato alternativo de Scarlett"),
    ],
    "assets/sol_assets_octdict/assets/game/contracts/Contracts_Icons_0.swf": [
        ("Coins_96.png", "resource", "monedas"),
        ("Oil_96.png", "resource", "petroleo"),
        ("WoodStack_04_96.png", "resource", "madera"),
        ("Energy_96.png", "resource", "energia"),
        ("Aluminum_96.png", "resource", "aluminio"),
        ("Copper_96.png", "resource", "cobre"),
        ("Gold_96.png", "resource", "oro"),
        ("Iron_96.png", "resource", "hierro"),
        ("Uranium_96.png", "resource", "uranio"),
        ("Star_96.png", "resource", "nivel"),
    ],
}


def main():
    parser = argparse.ArgumentParser(description="Extrae iconos de UI originales para la barra y el tutorial")
    parser.add_argument("--manifest", default="android-native/app/src/main/assets/extracted/manifest.json")
    parser.add_argument("--output", default="android-native/app/src/main/assets/extracted")
    parser.add_argument("--report", default="recovery/phase4j/resource_integration_report.json")
    args = parser.parse_args()

    manifest_path = ROOT / args.manifest
    entries = json.loads(manifest_path.read_text(encoding="utf-8"))
    existing = {entry["symbol"] for entry in entries}
    output = ROOT / args.output
    report = []
    for source, symbols in UI_SYMBOLS.items():
        swf = read_swf(ROOT / source)
        for symbol, category, purpose in symbols:
            if symbol in existing:
                report.append({"symbol": symbol, "status": "skipped", "reason": "ya existe"})
                continue
            result = export_symbol(swf, symbol, output)
            if not result:
                report.append({"symbol": symbol, "status": "missing"})
                continue
            entries.append({
                "swf": Path(source).name,
                "symbol": symbol,
                "source": source,
                "tag_id": result["tag_id"],
                "status": result["status"],
                "kind": result.get("kind"),
                "width": result.get("width", 0),
                "height": result.get("height", 0),
                "files": result.get("files", []),
                "provenance": f"4J UI: {category}: {purpose}",
            })
            existing.add(symbol)
            report.append({"symbol": symbol, "status": result["status"], "category": category, "purpose": purpose, "files": result.get("files", [])})
    manifest_path.write_text(json.dumps(entries, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    destination = ROOT / "recovery/phase4j/graphics/ui_icons.json"
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps({"integrated": report, "manifest_entries": len(entries)}, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"integrated": sum(1 for entry in report if entry["status"] == "extracted"), "skipped": sum(1 for entry in report if entry["status"] == "skipped"), "total": len(entries)}))


if __name__ == "__main__":
    main()
