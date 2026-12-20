#!/usr/bin/env python3
import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "recovery" / "phase4i"
ASSETS = ROOT / "android-native" / "app" / "src" / "main" / "assets"
ERRORS = []


def check(condition, message):
    if not condition:
        ERRORS.append(message)


def load(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    json_files = sorted(BASE.rglob("*.json")) + [
        ASSETS / "resource_manifest.json",
        ASSETS / "game-data" / "missions.json",
        ASSETS / "game-data" / "tutorial.json",
        ASSETS / "game-data" / "units.json",
        ASSETS / "game-data" / "buildings.json",
        ASSETS / "game-data" / "localization.json",
        ASSETS / "audio" / "manifest.json",
        ASSETS / "extracted" / "manifest.json",
    ]
    for path in json_files:
        try:
            json.loads(path.read_text(encoding="utf-8"))
        except Exception as error:
            ERRORS.append(f"JSON invalido {path.relative_to(ROOT)}: {error}")

    manifest = json.loads((ASSETS / "resource_manifest.json").read_text(encoding="utf-8"))["entries"]
    allowed = {"ORIGINAL", "RECOVERED", "GENERATED", "PLACEHOLDER"}
    for entry in manifest:
        check(entry["status"] in allowed, f"estado invalido {entry['status']} en {entry['id']}")
        if entry["file"]:
            path = ROOT / entry["file"]
            check(path.exists(), f"archivo del manifiesto no existe: {entry['file']}")
            if path.exists() and entry.get("sha256"):
                check(sha256(path) == entry["sha256"], f"sha256 del manifiesto no coincide: {entry['file']}")

    audio_manifest = json.loads((ASSETS / "audio" / "manifest.json").read_text(encoding="utf-8"))
    for entry in audio_manifest:
        path = ASSETS / entry["file"]
        check(path.exists(), f"audio no existe: {entry['file']}")
        if path.exists():
            check(sha256(path) == entry["sha256"], f"audio sha256 no coincide: {entry['file']}")
    inventory = load("recovery/phase4i/audio/audio_inventory.json")
    check(inventory["total"] == 488, f"audio inventario {inventory['total']} != 488")
    check(inventory["main_music_candidates"] is not None, "faltan candidatos de musica")

    extracted_manifest = json.loads((ASSETS / "extracted" / "manifest.json").read_text(encoding="utf-8"))
    for entry in extracted_manifest:
        if entry.get("status") != "extracted":
            continue
        for name in entry.get("files", []):
            check((ASSETS / "extracted" / name).exists(), f"archivo extraido no existe: {name}")

    buildings = json.loads((ASSETS / "game-data" / "buildings.json").read_text(encoding="utf-8"))
    missions = json.loads((ASSETS / "game-data" / "missions.json").read_text(encoding="utf-8"))
    tutorial = json.loads((ASSETS / "game-data" / "tutorial.json").read_text(encoding="utf-8"))
    units = json.loads((ASSETS / "game-data" / "units.json").read_text(encoding="utf-8"))
    levels = json.loads((ASSETS / "game-data" / "levels.json").read_text(encoding="utf-8"))
    check(len(buildings) >= 115, f"catalogo de edificios {len(buildings)} < 115")
    check(sum(1 for entry in buildings if entry.get("code")) == 115, "edificios historicos con code != 115")
    check(len(missions) == 863, f"misiones {len(missions)} != 863")
    check(sum(len(mission["tasks"]) for mission in missions) == 1795, "tareas de mision != 1795")
    check(len(tutorial) == 100, f"pasos de tutorial {len(tutorial)} != 100")
    check(len(units) == 1505, f"unidades {len(units)} != 1505")
    check(len(levels) == 85, f"niveles {len(levels)} != 85")

    railgun = load("recovery/phase4h/railgun/railgun_recovery.json")
    check(railgun["targets"] == 24, "RailGun != 24")
    symbols = load("recovery/phase4g/missing_symbols/symbol_resolution.json")
    check(symbols["targets"] == 77, "simbolos != 77")
    swfs = load("recovery/phase4g/missing_swf/swf_resolution.json")
    check(swfs["total"] == 2069, "SWF != 2069")
    extracted = load("recovery/phase4g/extracted/manifest.json")
    check(len(extracted["entries"]) == 3, "SWF extraidos != 3")

    required = [
        "recovery/phase4i/PHASE4I_FINAL_REPORT.md",
        "recovery/phase4i/resource_coverage.json",
        "recovery/phase4i/audio/audio_inventory.json",
        "recovery/phase4i/audio/AUDIO_REPORT.md",
        "recovery/phase4i/integration/integration_proposal.json",
    ]
    for path in required:
        check((ROOT / path).exists(), f"falta entregable {path}")

    status = subprocess.check_output(["git", "status", "--porcelain"], cwd=ROOT, text=True)
    allowed_prefixes = ("native/", "android-native/", "tools/", "recovery/")
    forbidden_suffixes = (".apk", ".aab", ".jks", ".so")
    for line in status.splitlines():
        target = line[3:].strip()
        check(target.startswith(allowed_prefixes), f"archivo fuera de las rutas permitidas: {target}")
        check(not target.endswith(forbidden_suffixes), f"artefacto prohibido: {target}")

    result = {"checks": len(json_files) + len(manifest) + len(audio_manifest), "errors": ERRORS}
    (BASE / "validation").mkdir(parents=True, exist_ok=True)
    (BASE / "validation" / "validation_result.json").write_text(json.dumps(result, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    lines = ["# Fase 4I - Validacion", "", f"Comprobaciones: {result['checks']}. Errores: {len(ERRORS)}.", ""]
    if ERRORS:
        lines.extend(f"- {error}" for error in ERRORS)
    else:
        lines.append("Todas las comprobaciones pasaron: JSON, hashes, manifiestos, audio, datos de juego, RailGun, 77 simbolos, 2.069 SWF y rutas protegidas.")
    (BASE / "validation" / "VALIDATION_REPORT.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    if ERRORS:
        print(f"FALLOS: {len(ERRORS)}")
        for error in ERRORS:
            print(" -", error)
        return 1
    print(f"OK: {result['checks']} comprobaciones")
    return 0


if __name__ == "__main__":
    sys.exit(main())
