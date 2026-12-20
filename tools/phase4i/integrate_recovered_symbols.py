#!/usr/bin/env python3
import argparse
import hashlib
import json
import shutil
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def png_size(path):
    data = path.read_bytes()
    if not data.startswith(b"\x89PNG"):
        return None, None
    return struct.unpack_from(">II", data, 16)


def main():
    parser = argparse.ArgumentParser(description="Anade simbolos recuperados al manifiesto extraido sin sobrescribir")
    parser.add_argument("--extracted", default="android-native/app/src/main/assets/extracted/manifest.json")
    parser.add_argument("--png-matches", default="recovery/cdn/references/candidates-missing-symbols.json")
    parser.add_argument("--recovered", default="recovery/phase4h/recovery_manifest.json")
    parser.add_argument("--cdn-manifest", default="recovery/cdn/manifest.json")
    parser.add_argument("--catalog", default="recovery/phase4h/catalog/library_catalog.json")
    parser.add_argument("--units-swf", default="recovery/phase4g/extracted/586c2e8bb0c04ffbe9ffa00c94396075")
    parser.add_argument("--output", default="recovery/phase4i/resource_manifest/integrated_symbols.json")
    args = parser.parse_args()

    extracted_path = ROOT / args.extracted
    entries = json.loads(extracted_path.read_text(encoding="utf-8"))
    existing = {entry["symbol"] for entry in entries}
    matches = json.loads((ROOT / args.png_matches).read_text(encoding="utf-8"))["matches"]
    recovered = json.loads((ROOT / args.recovered).read_text(encoding="utf-8"))["entries"]
    cdn = json.loads((ROOT / args.cdn_manifest).read_text(encoding="utf-8"))["entries"]
    catalog = json.loads((ROOT / args.catalog).read_text(encoding="utf-8"))["entries"]
    by_md5 = {}
    for entry in recovered:
        if entry.get("status") == "recovered" and entry.get("stored") is not False:
            by_md5[entry["file"].rsplit("/", 1)[-1].split(".")[0]] = "recovery/phase4h/recovered/" + entry["file"]
    for entry in cdn:
        if entry.get("status") == "recovered" and entry.get("detected_type") == "png":
            path = ROOT / "recovery/cdn" / entry["file"]
            digest = hashlib.md5(path.read_bytes()).hexdigest()
            by_md5[digest] = "recovery/cdn/" + entry["file"]

    integrated = []
    skipped = []
    for match in matches:
        symbol = match["missing_symbol"]
        if symbol in existing:
            skipped.append({"symbol": symbol, "reason": "ya existe"})
            continue
        source = by_md5.get(match["md5"])
        if not source:
            skipped.append({"symbol": symbol, "reason": "PNG no almacenado"})
            continue
        source_path = ROOT / source
        target = ROOT / "android-native/app/src/main/assets/extracted" / symbol
        if target.exists():
            skipped.append({"symbol": symbol, "reason": "destino existente"})
            continue
        shutil.copyfile(source_path, target)
        width, height = png_size(target)
        entries.append({
            "swf": match["missing_swf"],
            "symbol": symbol,
            "source": f"recovered:{match['md5']}",
            "tag_id": None,
            "status": "extracted",
            "kind": "recovered_png",
            "width": width or 0,
            "height": height or 0,
            "files": [symbol],
            "provenance": match["logical_path"],
        })
        existing.add(symbol)
        integrated.append({"symbol": symbol, "file": target.relative_to(ROOT).as_posix(), "md5": match["md5"]})

    units_dir = ROOT / args.units_swf / "images"
    if units_dir.exists():
        for symbol in ("Unit_Sea_AntiShip_Gold_Sparkles_NW_Anim.png", "Unit_Sea_AntiShip_Gold_Sparkles_SE_Anim.png"):
            if symbol in existing:
                skipped.append({"symbol": symbol, "reason": "ya existe"})
                continue
            jpg = units_dir / f"{symbol}.jpg"
            alpha = units_dir / f"{symbol}.alpha.png"
            if not jpg.exists() or not alpha.exists():
                skipped.append({"symbol": symbol, "reason": "archivo extraido ausente"})
                continue
            for source in (jpg, alpha):
                target = ROOT / "android-native/app/src/main/assets/extracted" / source.name
                if not target.exists():
                    shutil.copyfile(source, target)
            entries.append({
                "swf": "Units_Sea.swf",
                "symbol": symbol,
                "source": "recovered:586c2e8bb0c04ffbe9ffa00c94396075",
                "tag_id": None,
                "status": "extracted",
                "kind": "recovered_jpeg3",
                "width": 0,
                "height": 0,
                "files": [jpg.name, alpha.name],
                "provenance": "assets/game/units/Units_Sea.swf",
            })
            existing.add(symbol)
            integrated.append({"symbol": symbol, "file": jpg.name, "alpha": alpha.name})

    for entry in recovered:
        if entry.get("status") != "recovered" or entry.get("stored") is False:
            continue
        source_path = ROOT / "recovery/phase4h/recovered" / entry["file"]
        digest = hashlib.md5(source_path.read_bytes()).hexdigest()
        logical = catalog.get(digest, {}).get("logical_paths", [])
        if not logical:
            continue
        symbol = Path(logical[0]).name
        if symbol in existing:
            skipped.append({"symbol": symbol, "reason": "ya existe"})
            continue
        target = ROOT / "android-native/app/src/main/assets/extracted" / symbol
        if target.exists():
            skipped.append({"symbol": symbol, "reason": "destino existente"})
            continue
        shutil.copyfile(source_path, target)
        width, height = png_size(target)
        entries.append({
            "swf": "recovered",
            "symbol": symbol,
            "source": f"recovered:{digest}",
            "tag_id": None,
            "status": "extracted",
            "kind": "recovered_png",
            "width": width or 0,
            "height": height or 0,
            "files": [symbol],
            "provenance": logical[0],
        })
        existing.add(symbol)
        integrated.append({"symbol": symbol, "file": target.relative_to(ROOT).as_posix(), "md5": digest})

    extracted_path.write_text(json.dumps(entries, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    cumulative = [entry["symbol"] for entry in entries if str(entry.get("source", "")).startswith("recovered:")]
    report = {"integrated": integrated, "skipped": skipped, "total_entries": len(entries), "cumulative_recovered_symbols": len(cumulative)}
    (ROOT / args.output).parent.mkdir(parents=True, exist_ok=True)
    (ROOT / args.output).write_text(json.dumps(report, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"integrated": len(integrated), "skipped": len(skipped), "total": len(entries), "cumulative": len(cumulative)}))


if __name__ == "__main__":
    main()
