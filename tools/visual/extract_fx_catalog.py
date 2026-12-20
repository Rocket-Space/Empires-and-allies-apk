from __future__ import annotations

import argparse
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "extract"))

from symbols import export_symbol, load_swf

SETTINGS = ROOT / "mods" / "gameRevision_107829_settings" / "assets" / "29oct2012" / "gameSettings.xml"
OUT = ROOT / "build" / "visual-catalog" / "fx"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default=str(OUT))
    args = parser.parse_args()
    out = Path(args.out)
    root = ET.parse(SETTINGS).getroot()
    animations = {}
    for node in root.findall(".//animations/image"):
        asset = node.find("asset")
        animations[node.get("name")] = asset.get("url") if asset is not None else None
    fxs = {node.get("id"): node for node in root.find("FXs")}
    weapons = {node.get("id"): node for node in root.find("weapons")}
    anim_names = sorted({node.get("anim") for node in fxs.values() if node.get("anim")})
    manifest = {"animations": {}, "fxs": {}, "weapons": {}}
    counts = {"extracted": 0, "needs_render": 0, "missing": 0}
    for name in anim_names:
        url = animations.get(name)
        entry = {"name": name, "url": url, "status": "missing_definition"}
        if url:
            path, swf = load_swf(url)
            if swf is None:
                entry["status"] = "missing_swf"
            else:
                symbol = url.split(".swf/", 1)[1] if ".swf/" in url else url
                result = export_symbol(swf, symbol, OUT)
                if result is None:
                    entry["status"] = "missing_symbol"
                else:
                    entry.update(result)
                    entry["source"] = path.relative_to(ROOT).as_posix()
        counts["extracted" if entry["status"] == "extracted" else ("needs_render" if entry["status"] == "needs_render" else "missing")] += 1
        manifest["animations"][name] = entry
    for fx_id, node in fxs.items():
        anim = node.get("anim")
        manifest["fxs"][fx_id] = {"anim": anim, "status": manifest["animations"].get(anim, {}).get("status") if anim else None}
    for weapon_id, node in weapons.items():
        fields = {key: value for key, value in node.attrib.items() if key != "id"}
        fx_ids = sorted({
            part.strip()
            for key, value in fields.items() if key.lower().endswith("fx")
            for part in value.split(",") if part.strip()
        })
        manifest["weapons"][weapon_id] = {
            "fields": fields,
            "fxs": {
                fx_id: {
                    "anim": manifest["fxs"].get(fx_id, {}).get("anim"),
                    "status": manifest["fxs"].get(fx_id, {}).get("status"),
                }
                for fx_id in fx_ids
            },
        }
    out.mkdir(parents=True, exist_ok=True)
    (out / "manifest.json").write_text(json.dumps(manifest, indent=1))
    print(json.dumps({"animations": len(anim_names), "fxs": len(fxs), "weapons": len(weapons), **counts}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
