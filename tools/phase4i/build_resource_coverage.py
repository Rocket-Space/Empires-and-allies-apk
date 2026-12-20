#!/usr/bin/env python3
import argparse
import collections
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SUPPORTED = {"place", "build", "harvest", "resourceAdded", "inventoryAdded", "spend", "finishBuilding", "autoComplete", "inventoryCount", "countPlaced", "countState", "countPlacements"}


def load(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def main():
    parser = argparse.ArgumentParser(description="Cobertura de recursos de Fase 4I")
    parser.add_argument("--manifest", default="android-native/app/src/main/assets/resource_manifest.json")
    parser.add_argument("--audio", default="recovery/phase4i/audio/audio_inventory.json")
    parser.add_argument("--railgun", default="recovery/phase4h/railgun/railgun_recovery.json")
    parser.add_argument("--symbols", default="recovery/phase4g/missing_symbols/symbol_resolution.json")
    parser.add_argument("--swfs", default="recovery/phase4g/missing_swf/swf_resolution.json")
    parser.add_argument("--missions", default="android-native/app/src/main/assets/game-data/missions.json")
    parser.add_argument("--tutorial", default="android-native/app/src/main/assets/game-data/tutorial.json")
    parser.add_argument("--buildings", default="android-native/app/src/main/assets/game-data/buildings.json")
    parser.add_argument("--units", default="android-native/app/src/main/assets/game-data/units.json")
    parser.add_argument("--levels", default="android-native/app/src/main/assets/game-data/levels.json")
    parser.add_argument("--integrated", default="recovery/phase4i/resource_manifest/integrated_symbols.json")
    parser.add_argument("--output", default="recovery/phase4i/resource_coverage.json")
    parser.add_argument("--report", default="recovery/phase4i/RESOURCE_COVERAGE.md")
    args = parser.parse_args()

    manifest = load(args.manifest)["entries"]
    audio = load(args.audio)
    railgun = load(args.railgun)
    symbols = load(args.symbols)
    swfs = load(args.swfs)
    missions = load(args.missions)
    tutorial = load(args.tutorial)
    buildings = load(args.buildings)
    units = load(args.units)
    levels = load(args.levels)
    integrated = load(args.integrated)
    status = collections.Counter(entry["status"] for entry in manifest)
    tasks = [task for mission in missions for task in mission["tasks"]]
    supported = [task for task in tasks if task["action"] in SUPPORTED]
    output = {
        "resource_manifest": {
            "total": len(manifest),
            "status": dict(status),
            "by_category": dict(collections.Counter(entry["category"] for entry in manifest)),
        },
        "graphics": {
            "extracted_image_files": load("recovery/phase4h/extracted/manifest.json")["extracted_image_files"] if (ROOT / "recovery/phase4h/extracted/manifest.json").exists() else 0,
            "recovered_png": load("recovery/phase4h/extracted/manifest.json")["standalone_recovered_png"] if (ROOT / "recovery/phase4h/extracted/manifest.json").exists() else 0,
            "integrated_recovered_symbols": integrated.get("cumulative_recovered_symbols", len(integrated["integrated"])),
        },
        "audio": {
            "total_sounds": audio["total"],
            "formats": audio["by_format"],
            "categories": audio["by_category"],
            "music_candidates": len(audio["main_music_candidates"]),
            "main_theme_confirmed": False,
        },
        "tutorial": {"steps": len(tutorial), "implemented_wait_events": ["object_placed", "object_placed_client", "object_selected", "object_built", "build_complete", "market_buy_click", "store_opened", "task_click", "quest_completion", "inventory_click", "speech_popup_continue", "episode_continue", "contract_screen_loaded", "contract_market_buy_click"]},
        "missions": {"total": len(missions), "tasks": len(tasks), "supported_tasks": len(supported), "unsupported_tasks": len(tasks) - len(supported)},
        "buildings": {
            "total": len(buildings),
            "historical_building_defs": sum(1 for entry in buildings if entry.get("code")),
            "historical_build_time": sum(1 for entry in buildings if entry.get("build_ms_status") == "HISTORICAL"),
            "provisional_build_time": sum(1 for entry in buildings if entry.get("build_ms_status") == "PROVISIONAL"),
            "historical_production": sum(1 for entry in buildings if entry.get("production_status") == "HISTORICAL"),
            "unrecovered_production": sum(1 for entry in buildings if entry.get("production_status") == "UNRECOVERED"),
        },
        "units": {
            "total": len(units),
            "historical_train_time": sum(1 for entry in units if entry["train_ms_status"] == "HISTORICAL"),
            "provisional_train_time": sum(1 for entry in units if entry["train_ms_status"] == "PROVISIONAL"),
        },
        "level_curve": {"levels": len(levels), "max_level": max((entry["level"] for entry in levels), default=1)},
        "missing": {
            "railgun": railgun["summary"],
            "symbols_77": symbols["summary"],
            "swf_references": swfs["summary"],
        },
    }
    (ROOT / args.output).write_text(json.dumps(output, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    lines = [
        "# Fase 4I - Cobertura de recursos",
        "",
        "Separacion entre contenido original, recuperado y placeholder.",
        "",
        "| Bloque | Original/recuperado | Placeholder/provisional | Ausente |",
        "| --- | ---: | ---: | ---: |",
        f"| Manifiesto de recursos | {status.get('ORIGINAL', 0) + status.get('RECOVERED', 0)} | {status.get('PLACEHOLDER', 0) + status.get('GENERATED', 0)} | - |",
        f"| Edificios | {output['buildings']['historical_production']} con produccion historica | {output['buildings']['provisional_build_time']} tiempos de construccion provisionales | {output['buildings']['unrecovered_production']} sin produccion recuperada |",
        f"| Unidades | {output['units']['historical_train_time']} con tiempo historico | {output['units']['provisional_train_time']} provisionales | - |",
        f"| Misiones | {len(missions)} misiones cargadas | - | {output['missions']['unsupported_tasks']} tareas sin soporte de motor |",
        f"| Tutorial | {len(tutorial)} pasos extraidos | - | pasos de combate sin implementar |",
        f"| RailGun | {railgun['summary']['EXACT_MATCH']} exactos | {railgun['summary']['STRUCTURAL_CANDIDATE']} candidatos | - |",
        f"| 77 simbolos | - | - | {symbols['summary']['UNRESOLVED']} sin resolver |",
        f"| 2.069 referencias SWF | - | - | {swfs['summary']['UNRESOLVED']} sin recuperar |",
        "",
        "Los placeholders se marcan como PLACEHOLDER en el manifiesto y nunca se presentan como originales.",
    ]
    (ROOT / args.report).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({"manifest": dict(status), "missions_supported": len(supported), "missions_total": len(tasks)}))


if __name__ == "__main__":
    main()
