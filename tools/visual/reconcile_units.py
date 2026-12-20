from __future__ import annotations

import json
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SETTINGS = ROOT / "mods" / "gameRevision_107829_settings" / "assets" / "29oct2012" / "gameSettings.xml"
OLD_SETTINGS = ROOT / "assets" / "29oct2012" / "gameSettings.xml"
CONVERTED = ROOT / "gamesettings-converted.json"
OUT = ROOT / "build" / "visual-catalog" / "unit-reconciliation.json"


def xml_items(path: Path) -> list[ET.Element]:
    root = ET.parse(path).getroot()
    return list(root.find("items"))


def summarize_xml(items: list[ET.Element]) -> dict:
    buildable = [item for item in items if item.get("type") == "Buildable"]
    with_unit = [item for item in buildable if item.find("unit") is not None]
    subtype = Counter(item.get("subtype") or "none" for item in buildable)
    unit_subtype = Counter(item.get("subtype") or "none" for item in with_unit)
    unit_class = Counter(item.get("unitClass") or "none" for item in buildable if item.get("unitClass"))
    unit_token = Counter()
    for item in with_unit:
        for token in (item.find("unit").get("type") or "").split(","):
            unit_token[token.strip()] += 1
    return {
        "items": len(items),
        "named_items": len({item.get("name") for item in items if item.get("name")}),
        "buildable": len(buildable),
        "buildable_subtype": dict(sorted(subtype.items())),
        "buildable_with_unit": len(with_unit),
        "buildable_with_unit_subtype": dict(sorted(unit_subtype.items())),
        "buildable_unit_class": dict(sorted(unit_class.items())),
        "buildable_unit_type_tokens": dict(sorted(unit_token.items())),
        "npc_with_unit": sum(1 for item in items if item.get("type") == "npc" and item.find("unit") is not None),
        "baddie": sum(1 for item in items if item.get("type") == "Baddie"),
        "villain": sum(1 for item in items if item.get("type") == "villain"),
        "mercenary": sum(1 for item in items if item.get("type") == "mercenary"),
        "unit": sum(1 for item in items if item.get("type") == "unit"),
    }


def summarize_converted() -> dict:
    data = json.loads(CONVERTED.read_text())
    items = data["settings"]["items"]["item"]
    buildable = [item for item in items if item.get("-type") == "Buildable"]
    with_unit = [item for item in buildable if item.get("unit") is not None]
    names = {item.get("-name") for item in items if item.get("-name")}
    old_names = {item.get("name") for item in xml_items(OLD_SETTINGS) if item.get("name")}
    return {
        "items": len(items),
        "named_items": len(names),
        "buildable": len(buildable),
        "buildable_with_unit": len(with_unit),
        "buildable_subtype": dict(sorted(Counter(item.get("-subtype") or "none" for item in buildable).items())),
        "buildable_with_unit_subtype": dict(sorted(Counter(item.get("-subtype") or "none" for item in with_unit).items())),
        "matches_29oct2012_exactly": names == old_names,
        "29oct2012_named_items": len(old_names),
    }


def main() -> int:
    current = summarize_xml(xml_items(SETTINGS))
    old = summarize_xml(xml_items(OLD_SETTINGS))
    converted = summarize_converted()
    phase1 = current["buildable_subtype"].get("army", 0) + current["buildable_subtype"].get("air", 0) + current["buildable_subtype"].get("navy", 0)
    unit_node = current["buildable_with_unit"]
    report = {
        "revision": "107829",
        "phase1_total": 1469,
        "phase1_rule": "Buildable por subtype: army + air + navy",
        "phase1_recomputed": phase1,
        "phase1_breakdown": {
            "army": current["buildable_subtype"].get("army", 0),
            "air": current["buildable_subtype"].get("air", 0),
            "navy": current["buildable_subtype"].get("navy", 0),
        },
        "unit_node_total": unit_node,
        "unit_node_breakdown": current["buildable_with_unit_subtype"],
        "current": current,
        "old_29oct2012": old,
        "converted_json": converted,
        "notes": [
            "El total 1.469 de Fase 1 se obtiene sumando los Buildable con subtype army, air y navy de la revision 107829.",
            "El mismo total aparece si se cuentan los Buildable con nodo unit, pero el conjunto no es identico: incluye Player_Titan_ArmL_02 (sin subtype, pieza mega terrestre) y excluye Hospital Ship Clone (subtype navy sin nodo unit).",
            "gamesettings-converted.json coincide exactamente con los nombres de la revision 29oct2012, no con 107829.",
            "El recuento del JSON convertido no puede reconciliar 1.469: es otra revision y otros criterios.",
            "NPC, Baddies, villanos, mercenarios y los 2 items de tipo unit quedan fuera del total 1.469 por la definicion de Fase 1.",
        ],
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=1))
    print(json.dumps({
        "phase1_recomputed": phase1,
        "unit_node_total": unit_node,
        "unit_node_breakdown": current["buildable_with_unit_subtype"],
        "converted_json_buildable_with_unit": converted["buildable_with_unit"],
        "converted_matches_29oct2012": converted["matches_29oct2012_exactly"],
    }, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
