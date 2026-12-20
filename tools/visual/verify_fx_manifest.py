from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "extract"))

from symbols import resolve_swf


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", default=str(ROOT / "build" / "visual-catalog" / "fx" / "manifest.json"))
    parser.add_argument("--require-rendered", action="store_true")
    args = parser.parse_args()
    path = Path(args.manifest)
    if not path.exists():
        print(json.dumps({"error": f"manifest not found: {path}"}, indent=1))
        return 1
    manifest = json.loads(path.read_text())
    animations = manifest.get("animations", {})
    fxs = manifest.get("fxs", {})
    weapons = manifest.get("weapons", {})
    errors: list[str] = []
    warnings: list[str] = []
    missing_swf = []
    rendered = []
    frames = 0
    for name, entry in sorted(animations.items()):
        status = entry.get("status")
        if status not in ("extracted", "needs_render", "missing_swf", "missing_symbol", "missing_definition"):
            errors.append(f"{name}: estado desconocido {status}")
        if status == "missing_swf":
            url = entry.get("url") or ""
            if not url:
                errors.append(f"{name}: missing_swf sin url")
            else:
                if resolve_swf(url) is not None:
                    errors.append(f"{name}: marcado missing_swf pero el SWF existe")
                missing_swf.append({"name": name, "swf": url.split(".swf/")[0].split("/")[-1] + ".swf"})
        if entry.get("render_status") == "rendered":
            info = entry.get("rendered") or {}
            directory = ROOT / info.get("dir", "")
            sheet = ROOT / info.get("sheet", "")
            if not directory.is_dir():
                message = f"{name}: directorio renderizado ausente"
                errors.append(message) if args.require_rendered else warnings.append(message)
                continue
            if not sheet.exists():
                message = f"{name}: hoja ausente"
                errors.append(message) if args.require_rendered else warnings.append(message)
            meta_path = directory / "meta.json"
            if not meta_path.exists():
                errors.append(f"{name}: meta.json ausente")
                continue
            meta = json.loads(meta_path.read_text())
            for key in ("name", "url", "source", "symbol", "tag_id", "fps", "root", "rendered_frames", "timeline_frames", "origins", "columns", "cell"):
                if key not in meta:
                    errors.append(f"{name}: meta sin {key}")
            if len(meta.get("origins", [])) != meta.get("rendered_frames"):
                errors.append(f"{name}: origins != rendered_frames")
            files = sorted(directory.glob("frame-*.png"))
            if len(files) != meta.get("rendered_frames"):
                errors.append(f"{name}: fotogramas {len(files)} != {meta.get('rendered_frames')}")
            frames += len(files)
            rendered.append(name)
    for fx_id, entry in sorted(fxs.items()):
        animation = entry.get("anim")
        if animation and animation not in animations:
            errors.append(f"FX {fx_id}: animacion desconocida {animation}")
    relation_count = 0
    for weapon_id, weapon in sorted(weapons.items()):
        relations = weapon.get("fxs") or {}
        if not relations:
            errors.append(f"arma {weapon_id}: sin FX")
        for fx_id in relations:
            relation_count += 1
            if fx_id not in fxs:
                errors.append(f"arma {weapon_id}: FX desconocido {fx_id}")
    summary = {
        "manifest": path.as_posix(),
        "animations": len(animations),
        "fxs": len(fxs),
        "weapons": len(weapons),
        "weapon_fx_relations": relation_count,
        "missing_swf": len(missing_swf),
        "rendered_animations": len(rendered),
        "rendered_frames": frames,
        "errors": errors,
        "warnings": warnings,
        "missing_swf_items": missing_swf,
    }
    print(json.dumps(summary, indent=1))
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
