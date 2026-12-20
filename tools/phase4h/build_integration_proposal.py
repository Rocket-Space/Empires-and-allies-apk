#!/usr/bin/env python3
import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def load(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def main():
    parser = argparse.ArgumentParser(description="Propuesta de integracion de Fase 4H")
    parser.add_argument("--recovery", default="recovery/phase4h/recovery_manifest.json")
    parser.add_argument("--extracted", default="recovery/phase4h/extracted/manifest.json")
    parser.add_argument("--railgun", default="recovery/phase4h/railgun/railgun_recovery.json")
    parser.add_argument("--symbols", default="recovery/phase4g/missing_symbols/symbol_resolution.json")
    parser.add_argument("--swfs", default="recovery/phase4g/missing_swf/swf_resolution.json")
    parser.add_argument("--output", default="recovery/phase4h/integration/integration_proposal.json")
    parser.add_argument("--report", default="recovery/phase4h/integration/INTEGRATION_REPORT.md")
    args = parser.parse_args()

    recovery = load(args.recovery)
    extracted = load(args.extracted)
    railgun = load(args.railgun)
    symbols = load(args.symbols)
    swfs = load(args.swfs)

    stored = []
    for entry in recovery["entries"]:
        if entry.get("status") == "recovered" and entry.get("stored") is not False:
            path = ROOT / "recovery/phase4h/recovered" / entry["file"]
            stored.append({
                "file": entry["file"],
                "sha256": entry.get("sha256"),
                "md5": hashlib.md5(path.read_bytes()).hexdigest(),
                "source_url": entry.get("original_url"),
            })

    proposal = {
        "direct_integration": [],
        "adaptation_required": [
            {
                "name": "Unit_Sea_AntiShip_Gold_Sparkles_NW_Anim.png y Unit_Sea_AntiShip_Gold_Sparkles_SE_Anim.png",
                "origin": "recovery/cdn/swf/586c2e8bb0c04ffbe9ffa00c94396075.swf",
                "revision": "hash index 28396/28513: Units_Sea.swf",
                "hash": "9c75904bbc3872e4c68540b0740c7fdccf7607e3d341ff95ea23045b86c2ee8c",
                "symbol_id": "pendiente de mapear con SymbolClass",
                "dependencies": "Units_Sea.swf; 105/105 imagenes compartidas identicas",
                "compatibility": "Alta a nivel de simbolo; no reemplazar el SWF completo",
                "completes": "2 de las 610 referencias de simbolo",
            },
            {
                "name": f"{len(stored)} iconos de armas/vehiculos recuperados y verificados por MD5",
                "origin": "Wayback Machine, capturas de empire-zc/empire.static",
                "revision": "2011-2014",
                "hash": "MD5 igual al nombre hasheado de la URL",
                "symbol_id": "conocido por el indice hash:ruta; el id interno del SWF contenedor no",
                "dependencies": "bibliotecas de iconos declaradas en gameSettings",
                "compatibility": "El contenido es exacto; requiere reconstruir el contenedor SWF",
                "completes": "Ninguno de los 610 simbolos ausentes por nombre; son recursos historicos adicionales",
            },
        ],
        "reference_only": [
            {
                "name": "Miniseries011_Main",
                "hash": "da150a693e5995a096fbb2943a876e8a7cf43057528545b5631ff38678e33f0f",
                "reason": "No hay Miniseries011 en el repositorio ni referencia ausente que lo pida",
            },
            {
                "name": "Variante Seasons_April",
                "hash": "95cc4cd56ece62f99624689226976d507b075147c0f3a40a0bc5ddbfecd479ad",
                "reason": "40/40 simbolos ya existen en Seasons_April; solo 24/40 imagenes identicas",
            },
            {
                "name": "10 revisiones ZGame",
                "hash": "ver revision_inventory.json",
                "reason": "Son clientes historicos anteriores a 109338; no sustituyen al cliente actual",
            },
        ],
        "not_compatible": [
            {
                "name": "Reemplazar Units_Sea.swf por 586c2e8b completo",
                "reason": "La copia recuperada tiene 107 simbolos frente a 131 locales; faltarian 26 simbolos",
            },
            {
                "name": "Reemplazar Seasons_April.swf por d8353e16 completo",
                "reason": "Solo 24 de 40 imagenes decodificadas coinciden",
            },
            {
                "name": "Usar una revision ZGame como cliente ejecutable",
                "reason": "Son versiones anteriores y el cliente actual es 109338",
            },
        ],
        "pending_verification": [
            {
                "name": "24 FX RailGun",
                "count": railgun["summary"]["STRUCTURAL_CANDIDATE"],
                "reason": "Solo hay candidatos estructurales; faltan Plant_Weapon_FX.swf y Weapon_FX_01.swf",
            },
            {
                "name": "77 simbolos sin resolver",
                "count": symbols["summary"]["UNRESOLVED"],
                "reason": "Sin coincidencia en ZGame, SWF recuperados, bibliotecas locales, XML ni manifiestos",
            },
            {
                "name": "2.069 referencias SWF",
                "count": swfs["total"],
                "reason": "Ninguna biblioteca recuperada",
            },
            {
                "name": "RedTitanRailgunArm_01_90.png",
                "count": 1,
                "reason": "Hash documentado pero sin captura Wayback ni copia local",
            },
        ],
        "recovered_items": stored,
    }
    (ROOT / args.output).parent.mkdir(parents=True, exist_ok=True)
    (ROOT / args.output).write_text(json.dumps(proposal, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")

    lines = ["# Fase 4H - Evaluacion de integracion", "", "No se integra nada en el APK en esta fase.", ""]
    titles = {
        "direct_integration": "1. Integracion directa",
        "adaptation_required": "2. Adaptacion necesaria",
        "reference_only": "3. Solo referencia historica",
        "not_compatible": "4. No compatible",
        "pending_verification": "5. Pendiente de verificacion",
    }
    for key, title in titles.items():
        lines.append(f"## {title}")
        lines.append("")
        items = proposal[key]
        if not items:
            lines.append("Ninguno.")
        for item in items:
            lines.append(f"- **{item['name']}**")
            for field, value in item.items():
                if field != "name":
                    lines.append(f"  - {field}: {value}")
        lines.append("")
    lines.extend([
        "## Regla",
        "",
        "Ningun recurso se copia al APK, a `master` ni a una biblioteca existente. La propuesta solo documenta compatibilidad y evidencia.",
    ])
    (ROOT / args.report).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({key: len(value) for key, value in proposal.items() if isinstance(value, list)}))


if __name__ == "__main__":
    main()
