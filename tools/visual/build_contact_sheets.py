from __future__ import annotations

import argparse
import html
import json
import sys
from collections import defaultdict
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
ASSETS = ROOT / "android-native" / "app" / "src" / "main" / "assets"
OUT = ROOT / "build" / "visual-catalog" / "contact-sheets"
PREVIEW = ROOT / "docs" / "phase4" / "contact-sheets"
CELL = 176
LABEL = 34
COLUMNS = 6
ROWS = 5
PER_PAGE = COLUMNS * ROWS

sys.path.insert(0, str(ROOT / "tools" / "extract"))
from swf import read_swf
from swf_render import decode_bitmap


@lru_cache(maxsize=12)
def loaded_swf(path: str):
    return read_swf(ROOT / path)


@lru_cache(maxsize=512)
def bitmap_at(swf_path: str, tag_id: int) -> Image.Image | None:
    swf = loaded_swf(swf_path)
    tables = b""
    for tag in swf.tags:
        if tag.code == 8:
            tables = tag.payload
    for tag in swf.tags:
        if tag.code in (6, 20, 21, 35, 36) and len(tag.payload) >= 2:
            if int.from_bytes(tag.payload[:2], "little") == tag_id:
                return decode_bitmap(tag, tables)
    return None


def load_asset(base: Path, files: list[str]) -> Image.Image | None:
    png = next((name for name in files if name.lower().endswith(".png") and not name.lower().endswith(".alpha.png")), None)
    if png:
        path = base / png
        return Image.open(path).convert("RGBA") if path.exists() else None
    jpg = next((name for name in files if name.lower().endswith(".jpg")), None)
    if not jpg:
        return None
    path = base / jpg
    if not path.exists():
        return None
    image = Image.open(path).convert("RGBA")
    alpha_name = next((name for name in files if name.lower().endswith(".alpha.png")), None)
    if alpha_name and (base / alpha_name).exists():
        image.putalpha(Image.open(base / alpha_name).convert("RGBA").getchannel("A"))
    return image


def checkerboard(size: int) -> Image.Image:
    image = Image.new("RGBA", (size, size), (58, 58, 62, 255))
    draw = ImageDraw.Draw(image)
    step = 16
    for y in range(0, size, step):
        for x in range(0, size, step):
            if (x // step + y // step) % 2:
                draw.rectangle((x, y, x + step - 1, y + step - 1), fill=(78, 78, 84, 255))
    return image


FONT = None
for candidate in ("/system/fonts/Roboto-Regular.ttf", "/system/fonts/DroidSans.ttf", "/data/data/com.termux/files/usr/share/fonts/TTF/DejaVuSans.ttf"):
    if Path(candidate).exists():
        FONT = ImageFont.truetype(candidate, 12)
        break
if FONT is None:
    FONT = ImageFont.load_default()


def cell(entry: dict) -> Image.Image:
    image = checkerboard(CELL)
    sprite = entry.get("sprite")
    if sprite is not None:
        copy = sprite.copy()
        copy.thumbnail((CELL - 8, CELL - 8), Image.LANCZOS)
        image.alpha_composite(copy, ((CELL - copy.width) // 2, (CELL - copy.height) // 2))
    else:
        draw = ImageDraw.Draw(image)
        draw.text((8, CELL // 2 - 8), entry.get("reason", "missing")[:22], font=FONT, fill=(255, 120, 120, 255))
    draw = ImageDraw.Draw(image)
    label = entry.get("label", "")[:30]
    draw.rectangle((0, CELL - 14, CELL, CELL), fill=(0, 0, 0, 170))
    draw.text((4, CELL - 14), label, font=FONT, fill=(240, 240, 240, 255))
    return image


def build_page(entries: list[dict]) -> Image.Image:
    width = COLUMNS * CELL
    height = ROWS * (CELL + LABEL)
    page = Image.new("RGBA", (width, height), (24, 26, 30, 255))
    draw = ImageDraw.Draw(page)
    for index, entry in enumerate(entries):
        column = index % COLUMNS
        row = index // COLUMNS
        x = column * CELL
        y = row * (CELL + LABEL)
        page.alpha_composite(cell(entry), (x, y))
        draw.text((x + 4, y + CELL + 4), entry.get("meta", "")[:30], font=FONT, fill=(180, 190, 200, 255))
        draw.text((x + 4, y + CELL + 18), entry.get("sub", "")[:30], font=FONT, fill=(130, 150, 165, 255))
    return page


def groups_from_catalog(catalog: dict) -> dict[str, list[dict]]:
    groups: dict[str, list[dict]] = defaultdict(list)
    by_name = {item["name"]: item for item in catalog["items"] if item.get("name")}
    for item in catalog["items"]:
        if item["category"] == "unit":
            key = f"unit-{item['unit_branch'] or 'none'}"
        elif item["category"] == "enemy":
            key = "enemy"
        elif item["category"] == "villain":
            key = "villain"
        elif item["category"] == "mercenary":
            key = "mercenary"
        elif item["category"] == "npc":
            key = "npc"
        elif item["category"] == "building":
            key = "building"
        elif item["category"] == "prop":
            key = "prop"
        elif item["category"] == "decoration":
            key = "decoration"
        elif item["category"] == "consumable":
            key = "consumable"
        else:
            continue
        reference = next((ref for ref in item["references"] if ref["status"] in ("present", "alias")), None)
        if reference is None and item["category"] == "enemy":
            linked = next((link for link in item.get("linked_status", []) if link["status"] == "resolved" and link.get("name")), None)
            if linked is not None:
                target = by_name.get(linked["name"])
                if target is not None:
                    reference = next((ref for ref in target["references"] if ref["status"] in ("present", "alias")), None)
        sprite = None
        reason = "sin referencia"
        if reference is not None:
            sprite = bitmap_at(reference["swf_path"], reference["tag_id"])
            reason = reference["status"] if sprite is None else ""
        groups[key].append({
            "label": item["name"],
            "meta": item.get("code") or "",
            "sub": (item.get("unit_class") or item.get("subtype") or ""),
            "sprite": sprite,
            "reason": reason,
        })
    return groups


def static_group(name: str, entries: list[tuple[str, Image.Image | None, str]]) -> dict[str, list[dict]]:
    return {
        name: [
            {"label": label, "meta": "", "sub": meta, "sprite": sprite, "reason": "missing"}
            for label, sprite, meta in entries
        ]
    }


def terrain_group() -> dict[str, list[dict]]:
    data = json.loads((ASSETS / "game-data" / "terrain.json").read_text())
    entries = []
    for tileset_name, tileset in data["tilesets"].items():
        for tile_name, tile in tileset["tiles"].items():
            if tile.get("status") != "extracted":
                continue
            entries.append((tile_name, load_asset(ASSETS / "terrain" / tileset_name, tile["files"]), f"{tile['width']}x{tile['height']}"))
    return static_group("terrain", entries)


def road_group() -> dict[str, list[dict]]:
    data = json.loads((ASSETS / "roads" / "manifest.json").read_text())
    entries = []
    for index, tile in sorted(data["junctions"].items(), key=lambda pair: int(pair[0])):
        if tile.get("status") == "extracted":
            entries.append((f"junction {index}", load_asset(ASSETS / "roads", tile["files"]), tile["symbol"]))
    for name, tile in data["decorations"].items():
        if tile.get("status") == "extracted":
            entries.append((name, load_asset(ASSETS / "roads", tile["files"]), "decoracion"))
    return static_group("roads", entries)


def animation_group() -> dict[str, list[dict]]:
    data = json.loads((ASSETS / "animations" / "manifest.json").read_text())
    entries = []
    for name, animation in sorted(data.items()):
        if animation.get("status") != "extracted":
            continue
        sheet = load_asset(ASSETS / "animations", animation["files"])
        if sheet is None:
            continue
        frame_width = max(1, int(animation.get("frame_width") or 1))
        frame_height = max(1, int(animation.get("frame_height") or 1))
        first = sheet.crop((0, 0, min(frame_width, sheet.width), min(frame_height, sheet.height)))
        entries.append((name, first, f"{animation.get('num_frames')} frames"))
    return static_group("animations", entries)


def fx_groups() -> dict[str, list[dict]]:
    fx_dir = ROOT / "build" / "visual-catalog" / "fx"
    manifest_path = fx_dir / "manifest.json"
    if not manifest_path.exists():
        return {}
    manifest = json.loads(manifest_path.read_text())
    fx_entries = []
    weapon_entries = []
    for name, entry in sorted(manifest["animations"].items()):
        rendered = entry.get("rendered")
        if entry.get("render_status") != "rendered" or not rendered:
            continue
        frame_files = sorted((ROOT / rendered["dir"]).glob("frame-*.png"))
        if not frame_files:
            continue
        first = frame_files[0]
        image = Image.open(first).convert("RGBA")
        fx_entries.append({"label": name, "meta": "", "sub": f"{rendered['frames']} frames", "sprite": image, "reason": ""})
    for weapon_id, weapon in sorted(manifest["weapons"].items()):
        chosen = None
        for fx_id in weapon.get("fxs", {}):
            fx = manifest["fxs"].get(fx_id, {})
            animation = fx.get("anim")
            rendered = manifest["animations"].get(animation, {}).get("rendered")
            if rendered:
                frame_files = sorted((ROOT / rendered["dir"]).glob("frame-*.png"))
                if frame_files:
                    chosen = (fx_id, animation, frame_files[0])
                    break
        if chosen:
            fx_id, animation, first = chosen
            weapon_entries.append({
                "label": weapon_id,
                "meta": fx_id,
                "sub": animation or "",
                "sprite": Image.open(first).convert("RGBA"),
                "reason": "",
            })
    return {"fx": fx_entries, "weapons": weapon_entries}


def write_index(groups: dict[str, list[Path]]) -> None:
    rows = []
    for name, pages in sorted(groups.items()):
        links = " ".join(f'<a href="{html.escape(page.as_posix())}">{index + 1}</a>' for index, page in enumerate(pages))
        rows.append(f"<tr><td>{html.escape(name)}</td><td>{links}</td></tr>")
    document = f"""<!doctype html>
<html lang="es">
<meta charset="utf-8">
<title>Contact sheets - Empires & Allies</title>
<style>
body {{ background: #181a1e; color: #d8dee6; font-family: sans-serif; }}
a {{ color: #7fc4ff; }}
td {{ padding: 4px 12px; vertical-align: top; }}
</style>
<h1>Contact sheets</h1>
<input id="filter" placeholder="filtrar grupo">
<table id="groups"><thead><tr><th>Grupo</th><th>Paginas</th></tr></thead><tbody>
{''.join(rows)}
</tbody></table>
<script>
document.getElementById('filter').addEventListener('input', function () {{
  var value = this.value.toLowerCase();
  document.querySelectorAll('#groups tbody tr').forEach(function (row) {{
    row.style.display = row.cells[0].textContent.toLowerCase().indexOf(value) >= 0 ? '' : 'none';
  }});
}});
</script>
</html>
"""
    (OUT / "index.html").write_text(document)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--preview", action="store_true")
    parser.add_argument("--groups", default=None)
    args = parser.parse_args()
    catalog = json.loads((ROOT / "build" / "visual-catalog" / "catalog.json").read_text())
    groups = groups_from_catalog(catalog)
    groups.update(terrain_group())
    groups.update(road_group())
    groups.update(animation_group())
    groups.update(fx_groups())
    if args.groups:
        wanted = {name.strip() for name in args.groups.split(",")}
        groups = {name: entries for name, entries in groups.items() if name in wanted}
    OUT.mkdir(parents=True, exist_ok=True)
    pages_by_group: dict[str, list[Path]] = {}
    for name, entries in sorted(groups.items()):
        group_dir = OUT / name
        group_dir.mkdir(parents=True, exist_ok=True)
        pages = []
        for start in range(0, len(entries), PER_PAGE):
            page = build_page(entries[start:start + PER_PAGE])
            path = group_dir / f"page-{start // PER_PAGE + 1:03d}.png"
            page.convert("RGB").save(path)
            pages.append(path)
        pages_by_group[name] = pages
        print(f"{name}: {len(entries)} elementos, {len(pages)} paginas")
    write_index(pages_by_group)
    if args.preview:
        PREVIEW.mkdir(parents=True, exist_ok=True)
        for name, pages in pages_by_group.items():
            if pages:
                Image.open(pages[0]).save(PREVIEW / f"{name}-page-1.png")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
