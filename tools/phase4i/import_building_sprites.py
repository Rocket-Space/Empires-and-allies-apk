#!/usr/bin/env python3
import argparse
import csv
import json
import os
import subprocess
import tempfile
from collections import defaultdict
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
BUILDINGS = ROOT / "android-native/app/src/main/assets/game-data/buildings.json"
EXTRACTED = ROOT / "android-native/app/src/main/assets/extracted"
MANIFEST = EXTRACTED / "manifest.json"
ASSETS = ROOT / "assets"
SNAPSHOT_ORDER = ["sol_assets_octdict", "sol_assets_old", "sol_assets_dict1_only", "sol_assets_unknown", "sol_assets_dict1"]


def find_ffdec_jar():
    candidates = [Path.home() / "downloads/ffdec/ffdec-cli.jar", ROOT / "tools/ffdec/ffdec-cli.jar"]
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    raise SystemExit("ffdec-cli.jar not found")


def run_ffdec(args):
    jar = str(find_ffdec_jar())
    result = subprocess.run(["java", "-jar", jar] + args, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"ffdec failed: {args}\n{result.stdout[-1500:]}\n{result.stderr[-1500:]}")


def swf_candidates(basename):
    hits = []
    for path in ASSETS.rglob(basename):
        snapshot = next((name for name in SNAPSHOT_ORDER if name in str(path)), "zzz")
        hits.append((SNAPSHOT_ORDER.index(snapshot) if snapshot in SNAPSHOT_ORDER else 99, str(path), path))
    return [path for _, _, path in sorted(hits)]


def symbol_map(swf_path, work):
    out = work / "symbols"
    run_ffdec(["-format", "symbolClass:csv", "-export", "symbolClass", str(out), str(swf_path)])
    csv_path = out / "symbols.csv"
    mapping = {}
    if csv_path.is_file():
        for line in csv_path.read_text(encoding="utf-8", errors="ignore").splitlines():
            if ";" not in line:
                continue
            left, name = line.rsplit(";", 1)
            if left.strip().isdigit():
                mapping[name.strip().strip('"')] = int(left)
    return mapping


def export_images(swf_path, ids, work, tag):
    out = work / tag
    ranges = ",".join(str(i) for i in ids)
    run_ffdec(["-format", "image:png", "-selectid", ranges, "-export", "image", str(out), str(swf_path)])
    return out


def export_sprites(swf_path, ids, work, tag):
    out = work / tag
    ranges = ",".join(str(i) for i in ids)
    frames = ",".join(f"{i}:1" for i in ids)
    run_ffdec(["-format", "sprite:png", "-selectid", ranges, "-select", frames, "-export", "sprite", str(out), str(swf_path)])
    return out


def save_optimized(image, symbol):
    if max(image.size) > 320:
        image.thumbnail((320, 320), Image.LANCZOS)
    alpha = image.split()[3]
    image.convert("RGB").save(EXTRACTED / f"{symbol}.jpg", quality=88, optimize=True)
    rgba_alpha = Image.new("RGBA", alpha.size, (255, 255, 255, 255))
    rgba_alpha.putalpha(alpha)
    rgba_alpha.save(EXTRACTED / f"{symbol}.alpha.png", optimize=True)
    return [f"{symbol}.jpg", f"{symbol}.alpha.png"], image.width, image.height


def convert_existing_pngs(manifest):
    converted = 0
    for entry in manifest:
        if entry.get("kind") != "sprite-png":
            continue
        path = EXTRACTED / entry["symbol"]
        if not path.is_file():
            continue
        image = Image.open(path).convert("RGBA")
        files, width, height = save_optimized(image, entry["symbol"])
        path.unlink()
        entry["files"] = files
        entry["width"] = width
        entry["height"] = height
        converted += 1
    if converted:
        MANIFEST.write_text(json.dumps(manifest, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"converted existing PNGs to jpg+alpha: {converted}", flush=True)


def main():
    parser = argparse.ArgumentParser(description="Import missing building/unit sprite PNGs from local SWFs")
    parser.add_argument("--prefix", action="append", default=["Buildings_", "Bldg_"], help="SWF basename prefixes to process")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    buildings = json.loads(BUILDINGS.read_text(encoding="utf-8"))
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    existing = {entry["symbol"] for entry in manifest if entry.get("status") == "extracted"}
    convert_existing_pngs(manifest)
    on_disk = {p.name for p in EXTRACTED.glob("*.png") if not p.name.endswith(".alpha.png")}
    orphans = on_disk - existing
    if orphans:
        by_swf = defaultdict(list)
        for entry in buildings:
            image = entry.get("image") or ""
            if ".swf/" in image:
                swf_part, symbol = image.split(".swf/", 1)
                if symbol in orphans:
                    by_swf[os.path.basename(swf_part + ".swf")].append(symbol)
        for basename, symbols in sorted(by_swf.items()):
            candidates = swf_candidates(basename)
            if not candidates:
                continue
            mapping = symbol_map(candidates[0], Path(tempfile.mkdtemp(prefix="reconcile-")))
            for symbol in symbols:
                image = Image.open(EXTRACTED / symbol).convert("RGBA")
                manifest.append({
                    "swf": basename,
                    "symbol": symbol,
                    "source": str(candidates[0].relative_to(ROOT)),
                    "tag_id": mapping.get(symbol, 0),
                    "status": "extracted",
                    "kind": "sprite-png",
                    "width": image.width,
                    "height": image.height,
                    "files": [symbol],
                })
                existing.add(symbol)
        MANIFEST.write_text(json.dumps(manifest, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"reconciled orphans={len(orphans)}", flush=True)

    needed = defaultdict(list)
    for entry in buildings:
        image = entry.get("image") or ""
        if ".swf/" not in image:
            continue
        swf_part, symbol = image.split(".swf/", 1)
        basename = os.path.basename(swf_part + ".swf")
        if not any(basename.startswith(prefix) for prefix in args.prefix):
            continue
        if symbol not in existing:
            needed[basename].append(symbol)

    total_found = 0
    total_missing = 0
    work = Path(tempfile.mkdtemp(prefix="sprite-import-"))
    for basename in sorted(needed):
        symbols = sorted(set(needed[basename]))
        candidates = swf_candidates(basename)
        if not candidates:
            print(f"{basename}: NO LOCAL SWF ({len(symbols)} needed)")
            total_missing += len(symbols)
            continue
        chosen = None
        mapping = {}
        for candidate in candidates:
            candidate_map = symbol_map(candidate, work / basename.replace(".swf", ""))
            hits = [s for s in symbols if s in candidate_map]
            if len(hits) > len(chosen or []):
                chosen = hits
                mapping = candidate_map
                path = candidate
            if len(hits) == len(symbols):
                break
        if not chosen:
            print(f"{basename}: symbols not in any local SWF copy ({len(symbols)} needed)")
            total_missing += len(symbols)
            continue
        ids = [mapping[s] for s in chosen]
        tag = basename.replace(".swf", "").replace("/", "_")
        image_dir = export_images(path, ids, work, tag + "-img")
        found = {}
        for symbol in chosen:
            wanted = image_dir / f"{mapping[symbol]}_{symbol}.png"
            if wanted.is_file():
                found[symbol] = wanted
        missing = [s for s in chosen if s not in found]
        if missing:
            sprite_dir = export_sprites(path, [mapping[s] for s in missing], work, tag + "-spr")
            for symbol in missing:
                frames = sorted(sprite_dir.glob(f"DefineSprite_{mapping[symbol]}_*/*.png"))
                if frames:
                    found[symbol] = frames[0]
        print(f"{basename}: {len(found)}/{len(symbols)} from {path.relative_to(ROOT)}", flush=True)
        for symbol, source_png in sorted(found.items()):
            image = Image.open(source_png).convert("RGBA")
            if not args.dry_run:
                files, width, height = save_optimized(image, symbol)
                manifest.append({
                    "swf": basename,
                    "symbol": symbol,
                    "source": str(path.relative_to(ROOT)),
                    "tag_id": mapping[symbol],
                    "status": "extracted",
                    "kind": "sprite-png",
                    "width": width,
                    "height": height,
                    "files": files,
                })
            total_found += 1
            existing.add(symbol)
        if not args.dry_run and found:
            MANIFEST.write_text(json.dumps(manifest, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        total_missing += len(symbols) - len(found)

    if not args.dry_run:
        MANIFEST.write_text(json.dumps(manifest, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"TOTAL imported={total_found} missing={total_missing} manifest_entries={len(manifest)}")


if __name__ == "__main__":
    main()
