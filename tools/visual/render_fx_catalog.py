from __future__ import annotations

import gc
import json
import math
import sys
import time
from collections import defaultdict
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "extract"))

from symbols import resolve_swf
from swf_render import Renderer, parse_document

FX_DIR = ROOT / "build" / "visual-catalog" / "fx"
OUT = ROOT / "build" / "visual-catalog" / "fx-rendered"
MAX_FRAMES_PER_ANIMATION = 120
MAX_TOTAL_FRAMES = 20000


def build_sheet(target: Path, frame_files: list[Path]) -> dict:
    columns = max(1, int(math.ceil(math.sqrt(len(frame_files)))))
    sizes = []
    for path in frame_files:
        with Image.open(path) as image:
            sizes.append(image.size)
    cell_width = max(width for width, _ in sizes)
    cell_height = max(height for _, height in sizes)
    rows = int(math.ceil(len(frame_files) / columns))
    sheet = Image.new("RGBA", (columns * cell_width, rows * cell_height), (0, 0, 0, 0))
    for index, path in enumerate(frame_files):
        with Image.open(path) as image:
            x = (index % columns) * cell_width + (cell_width - image.width) // 2
            y = (index // columns) * cell_height + (cell_height - image.height) // 2
            sheet.alpha_composite(image.convert("RGBA"), (x, y))
    sheet.save(target / "sheet.png")
    return {"columns": columns, "cell": [cell_width, cell_height], "rows": rows}


def main() -> int:
    manifest = json.loads((FX_DIR / "manifest.json").read_text())
    animations = json.loads((ROOT / "android-native" / "app" / "src" / "main" / "assets" / "game-data" / "animations.json").read_text())
    pending = {
        name: entry for name, entry in manifest["animations"].items()
        if entry["status"] == "needs_render" and entry.get("url")
    }
    grouped: dict[str, list[tuple[str, dict]]] = defaultdict(list)
    for name, entry in pending.items():
        path = resolve_swf(entry["url"])
        if path is not None:
            grouped[path.as_posix()].append((name, entry))
    counts = {"animations": 0, "frames": 0, "skipped": 0, "errors": 0}
    started = time.time()
    for path_text, entries in sorted(grouped.items()):
        if counts["frames"] >= MAX_TOTAL_FRAMES:
            counts["skipped"] += len(entries)
            continue
        doc = parse_document(Path(path_text))
        symbols = {name: tag_id for tag_id, name in doc.names.items()}
        renderer = Renderer(doc)
        for name, entry in entries:
            if counts["frames"] >= MAX_TOTAL_FRAMES:
                counts["skipped"] += 1
                continue
            symbol = entry["url"].split(".swf/", 1)[1] if ".swf/" in entry["url"] else entry["url"]
            tag_id = symbols.get(symbol)
            sprite = doc.sprites.get(tag_id) if tag_id is not None else None
            if sprite is None:
                entry["render_status"] = "missing_symbol"
                counts["errors"] += 1
                continue
            target = OUT / name
            target.mkdir(parents=True, exist_ok=True)
            frame_files = []
            origins = []
            for index in range(min(len(sprite.frames), MAX_FRAMES_PER_ANIMATION)):
                if counts["frames"] >= MAX_TOTAL_FRAMES:
                    break
                rendered = renderer.render(tag_id, index)
                if rendered is None:
                    continue
                path = target / f"frame-{index:03d}.png"
                rendered.image.save(path)
                frame_files.append(path)
                origins.append([round(rendered.origin_x, 3), round(rendered.origin_y, 3)])
                counts["frames"] += 1
            renderer.cache.clear()
            if not frame_files:
                entry["render_status"] = "empty"
                counts["errors"] += 1
                continue
            grid = build_sheet(target, frame_files)
            definition = animations.get(name, {})
            meta = {
                "name": name,
                "url": entry["url"],
                "source": path_text,
                "symbol": symbol,
                "tag_id": tag_id,
                "fps": definition.get("fps"),
                "root": definition.get("root"),
                "declared_frames": definition.get("num_frames"),
                "rendered_frames": len(frame_files),
                "timeline_frames": len(sprite.frames),
                "origins": origins,
                **grid,
            }
            (target / "meta.json").write_text(json.dumps(meta, indent=1))
            entry["render_status"] = "rendered"
            entry["rendered"] = {
                "frames": len(frame_files),
                "dir": target.relative_to(ROOT).as_posix(),
                "sheet": (target / "sheet.png").relative_to(ROOT).as_posix(),
                "origins": origins[:3],
            }
            counts["animations"] += 1
        del renderer
        del doc
        gc.collect()
    (FX_DIR / "manifest.json").write_text(json.dumps(manifest, indent=1))
    counts["seconds"] = round(time.time() - started, 1)
    print(json.dumps(counts, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
