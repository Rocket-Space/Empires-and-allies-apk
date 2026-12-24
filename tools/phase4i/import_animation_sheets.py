#!/usr/bin/env python3
import argparse
import json
import subprocess
import tempfile
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
ASSETS = ROOT / "assets"
ANIMATIONS = ROOT / "android-native/app/src/main/assets/animations"
MANIFEST = ANIMATIONS / "manifest.json"
DEFS = ROOT / "android-native/app/src/main/assets/game-data/animations.json"
SNAPSHOT_ORDER = ["sol_assets_octdict", "sol_assets_old", "sol_assets_dict1_only", "sol_assets_unknown", "sol_assets_dict1"]


def find_ffdec_jar():
    candidates = [Path.home() / "downloads/ffdec/ffdec-cli.jar", ROOT / "tools/ffdec/ffdec-cli.jar"]
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    raise SystemExit("ffdec-cli.jar not found")


def run_ffdec(args):
    result = subprocess.run(["java", "-jar", str(find_ffdec_jar())] + args, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"ffdec failed: {args}\n{result.stdout[-1200:]}\n{result.stderr[-1200:]}")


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


def main():
    parser = argparse.ArgumentParser(description="Import animation sheets from local SWFs")
    args = parser.parse_args()
    defs = json.loads(DEFS.read_text(encoding="utf-8"))
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8")) if MANIFEST.is_file() else {}
    targets = {}
    for name, definition in defs.items():
        url = definition.get("url") or ""
        if name.startswith("Bldg_Bld_3x3") or name.startswith("Bldg_Bld_4") or "_Start.swf" in url or name.startswith("AvatarBill"):
            if name not in manifest:
                targets[name] = definition
    print(f"targets={len(targets)}", flush=True)
    work = Path(tempfile.mkdtemp(prefix="anim-import-"))
    maps = {}
    imported = 0
    for name in sorted(targets):
        definition = targets[name]
        symbol = definition.get("symbol") or ""
        url = definition.get("url") or ""
        swf_name = url.split("/")[-2] if "/" in url else ""
        candidates = swf_candidates(swf_name)
        done = False
        for candidate in candidates:
            key = str(candidate)
            if key not in maps:
                maps[key] = symbol_map(candidate, work / swf_name.replace(".swf", ""))
            mapping = maps[key]
            if symbol not in mapping:
                continue
            tag_id = mapping[symbol]
            out = work / (name.replace("/", "_") + f"-{candidate.parent.name}")
            sheet = None
            run_ffdec(["-format", "image:png", "-selectid", str(tag_id), "-export", "image", str(out), str(candidate)])
            exported = sorted(out.glob(f"{tag_id}_*.png"))
            if exported:
                sheet = Image.open(exported[0]).convert("RGBA")
            if sheet is None:
                run_ffdec(["-format", "sprite:png", "-selectid", str(tag_id), "-export", "sprite", str(out), str(candidate)])
                folders = sorted(out.glob(f"DefineSprite_{tag_id}_*"))
                frames = []
                if folders:
                    frames = sorted(
                        [p for p in folders[0].glob("*.png") if p.stem.isdigit()],
                        key=lambda p: int(p.stem),
                    )
                if not frames:
                    continue
                frame_w = int(round(definition.get("frame_width") or frames[0].width))
                frame_h = int(round(definition.get("frame_height") or frames[0].height))
                sheet = Image.new("RGBA", (frame_w * len(frames), frame_h), (0, 0, 0, 0))
                for index, frame_path in enumerate(frames):
                    frame = Image.open(frame_path).convert("RGBA").resize((frame_w, frame_h), Image.LANCZOS)
                    sheet.paste(frame, (index * frame_w, 0), frame)
            alpha = sheet.split()[3]
            sheet.convert("RGB").save(ANIMATIONS / f"{symbol}.jpg", quality=88, optimize=True)
            rgba_alpha = Image.new("RGBA", alpha.size, (255, 255, 255, 255))
            rgba_alpha.putalpha(alpha)
            rgba_alpha.save(ANIMATIONS / f"{symbol}.alpha.png", optimize=True)
            manifest[name] = {
                "symbol": symbol,
                "tag_id": tag_id,
                "status": "extracted",
                "kind": "sprite-png",
                "width": sheet.width,
                "height": sheet.height,
                "files": [f"{symbol}.jpg", f"{symbol}.alpha.png"],
                "url": url,
                "source": str(candidate.relative_to(ROOT)),
                "fps": definition.get("fps") or 0,
                "num_frames": definition.get("num_frames") or len(frames),
                "frame_width": definition.get("frame_width") or frame_w,
                "frame_height": definition.get("frame_height") or frame_h,
                "root": definition.get("root") or "0,0",
            }
            MANIFEST.write_text(json.dumps(manifest, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
            imported += 1
            print(f"{name}: sheet {sheet.width}x{sheet.height} from {candidate.relative_to(ROOT)}", flush=True)
            done = True
            break
        if not done:
            print(f"{name}: NOT FOUND ({symbol} in {swf_name})", flush=True)
    print(f"TOTAL imported={imported} manifest={len(manifest)}")


if __name__ == "__main__":
    main()
