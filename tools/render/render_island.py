from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
ASSETS = ROOT / "android-native" / "app" / "src" / "main" / "assets"
CELL = 64.0


def project(x: float, y: float, z: float = 0.0) -> tuple[float, float]:
    return ((x - y) * CELL / 2.0, (x + y) * CELL / 2.0 - z)


def parse_pair(raw: str | None) -> tuple[float, float]:
    if not raw:
        return (0.0, 0.0)
    parts = raw.split(",")
    if len(parts) < 2:
        return (0.0, 0.0)
    return (float(parts[0]), float(parts[1]))


def depth_key(x: float, y: float, z: float, w: float, h: float) -> float:
    return (x + y) * CELL / 2.0 - z + 0.5 * math.sqrt(w * w + h * h) * CELL


def load_sprite(base_dir: Path, names: list[str]) -> Image.Image | None:
    png = next((n for n in names if n.lower().endswith(".png") and not n.lower().endswith(".alpha.png")), None)
    if png:
        path = base_dir / png
        return Image.open(path).convert("RGBA") if path.exists() else None
    jpg = next((n for n in names if n.lower().endswith(".jpg")), None)
    if not jpg:
        return None
    path = base_dir / jpg
    if not path.exists():
        return None
    base = Image.open(path).convert("RGBA")
    alpha_name = next((n for n in names if n.lower().endswith(".alpha.png")), None)
    if not alpha_name:
        return base
    alpha_path = base_dir / alpha_name
    if not alpha_path.exists():
        return base
    alpha = Image.open(alpha_path).convert("RGBA")
    base.putalpha(alpha.getchannel("A"))
    return base


def clip_diamond(sprite: Image.Image) -> Image.Image:
    from PIL import ImageDraw
    mask = Image.new("L", sprite.size, 0)
    ImageDraw.Draw(mask).polygon(
        [(sprite.width / 2, 0), (sprite.width, sprite.height / 2), (sprite.width / 2, sprite.height), (0, sprite.height / 2)],
        fill=255,
    )
    out = sprite.copy()
    out.putalpha(Image.composite(sprite.getchannel("A"), Image.new("L", sprite.size, 0), mask))
    return out


def paste(canvas: Image.Image, sprite: Image.Image, left: float, top: float, zoom: float, origin: tuple[float, float]) -> None:
    x = origin[0] + left * zoom
    y = origin[1] + top * zoom
    width = max(1, int(round(sprite.width * zoom)))
    height = max(1, int(round(sprite.height * zoom)))
    if x > canvas.width or y > canvas.height or x + width < 0 or y + height < 0:
        return
    scaled = sprite.resize((width, height), Image.LANCZOS)
    canvas.alpha_composite(scaled, (int(round(x)), int(round(y))))


def symbol_of(url: str | None) -> str | None:
    if not url or ".swf/" not in url:
        return None
    return url.split(".swf/", 1)[1]


def junction_index(mask: str) -> int:
    table = {
        "0000": 0, "1111": 9, "0110": 1, "0011": 2, "1001": 3, "1100": 4,
        "1101": 5, "1110": 6, "0111": 7, "1011": 8, "1010": 10, "0101": 11,
        "0010": 12, "0001": 13, "1000": 14, "0100": 15,
    }
    return table.get(mask, 0)


def expand_roads(segments: list[str]) -> set[tuple[int, int]]:
    cells: set[tuple[int, int]] = set()
    for segment in segments:
        ends = segment.split("|")
        if len(ends) != 2:
            continue
        x1, y1 = (int(v) for v in ends[0].split(",")[:2])
        x2, y2 = (int(v) for v in ends[1].split(",")[:2])
        if x1 == x2:
            for y in range(min(y1, y2), max(y1, y2) + 1):
                cells.add((x1, y))
        elif y1 == y2:
            for x in range(min(x1, x2), max(x1, x2) + 1):
                cells.add((x, y1))
    return cells


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default=str(ROOT / "docs" / "phase3" / "captures" / "isla-inicial.png"))
    parser.add_argument("--width", type=int, default=1080)
    parser.add_argument("--height", type=int, default=1920)
    parser.add_argument("--zoom", type=float, default=0.5)
    parser.add_argument("--center-x", type=float, default=None)
    parser.add_argument("--center-y", type=float, default=None)
    parser.add_argument("--clip-tiles", action="store_true")
    args = parser.parse_args()

    terrain = json.loads((ASSETS / "game-data" / "terrain.json").read_text())
    roads = json.loads((ASSETS / "game-data" / "roads.json").read_text())
    island = json.loads((ASSETS / "initial-island.json").read_text())
    items = {item["id"]: item for item in json.loads((ASSETS / "game-data" / "island-items.json").read_text())}
    manifest = json.loads((ASSETS / "extracted" / "manifest.json").read_text())
    files_by_symbol: dict[str, list[str]] = {}
    for entry in manifest:
        if entry["status"] == "extracted" and entry["files"]:
            files_by_symbol.setdefault(entry["symbol"], entry["files"])

    center = (
        args.center_x if args.center_x is not None else terrain["camera"]["x"],
        args.center_y if args.center_y is not None else terrain["camera"]["y"],
    )
    projected = project(center[0], center[1])
    origin = (args.width / 2 - projected[0] * args.zoom, args.height / 2 - projected[1] * args.zoom)
    canvas = Image.new("RGBA", (args.width, args.height), (14, 34, 48, 255))

    water = []
    land = []
    for island_layout in terrain["islands"]:
        tileset = terrain["tilesets"].get(island_layout["tileset"])
        if not tileset:
            continue
        for tile in island_layout["tiles"]:
            info = tileset["tiles"].get(tile["type"])
            if not info or info.get("status") != "extracted":
                continue
            sprite = load_sprite(ASSETS / "terrain" / island_layout["tileset"], info["files"])
            if sprite is None:
                continue
            chunk = (sprite, tile["x"] * terrain["tile_span"], tile["y"] * terrain["tile_span"])
            (water if island_layout["water"] else land).append(chunk)

    for sprite, cx, cy in water + land:
        top = project(cx, cy)
        tile = clip_diamond(sprite) if args.clip_tiles else sprite
        paste(canvas, tile, top[0] - sprite.width / 2, top[1], args.zoom, origin)

    cells = expand_roads(island.get("roads") or [])
    for x, y in sorted(cells, key=lambda cell: (cell[1], cell[0])):
        mask = "".join("1" if neighbour in cells else "0" for neighbour in ((x, y - 1), (x + 1, y), (x, y + 1), (x - 1, y)))
        tile = roads["junctions"].get(str(junction_index(mask)))
        if not tile or tile.get("status") != "extracted":
            continue
        sprite = load_sprite(ASSETS / "roads", tile["files"])
        if sprite is None:
            continue
        top = project(x, y)
        paste(canvas, sprite, top[0] - CELL / 2, top[1], args.zoom, origin)

    drawables = []
    for index, obj in enumerate(island.get("objects") or []):
        item = items.get(obj["itemName"])
        if not item:
            continue
        image_def = next((img for img in item.get("images", []) if img.get("name") == "sw" and img.get("url")), None)
        if image_def is None:
            image_def = next((img for img in item.get("images", []) if img.get("url")), None)
        symbol = symbol_of(image_def.get("url") if image_def else None) or item.get("symbol")
        names = files_by_symbol.get(symbol or "")
        if not names:
            continue
        sprite = load_sprite(ASSETS / "extracted", names)
        if sprite is None:
            continue
        x, y, z = (float(v) for v in obj["position"].split(",")[:3])
        offset = parse_pair(image_def.get("offset") if image_def else item.get("offset"))
        width, height = float(item["width"]), float(item["height"])
        drawables.append((depth_key(x, y, z, width, height), index, sprite, x, y, z, offset, height))
    drawables.sort(key=lambda entry: (entry[0], entry[1]))
    for _, _, sprite, x, y, z, offset, height in drawables:
        base = project(x, y, z)
        paste(canvas, sprite, base[0] - sprite.width / 2 + offset[0], base[1] - sprite.height + height * CELL + offset[1], args.zoom, origin)

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    canvas.convert("RGB").save(out)
    print(f"{out} {args.width}x{args.height} zoom={args.zoom} objetos={len(drawables)} terreno={len(water) + len(land)} carreteras={len(cells)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
