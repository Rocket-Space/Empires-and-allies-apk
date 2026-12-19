from __future__ import annotations

import struct
import zlib
from pathlib import Path

from extract_assets import decode_lossless, jpeg_tables, merge_tables, png_alpha, png_rgba, sanitize
from swf import read_swf

ROOT = Path(__file__).resolve().parents[2]
ASSETS = ROOT / "assets"
MODS = ROOT / "mods"

PRECEDENCE = (
    "sol_assets_octdict",
    "sol_assets_old",
    "NEWER_",
    "SAME_",
    "OLDER_",
    "UNKNOWN_",
    "mods/",
)

BITMAP_TAGS = {6, 20, 21, 35, 36}


def source_rank(path: Path) -> tuple[int, int, str]:
    text = path.as_posix()
    for index, token in enumerate(PRECEDENCE):
        if token in text:
            return (index, len(text), text)
    return (len(PRECEDENCE), len(text), text)


def resolve_swf(relative: str) -> Path | None:
    swf_path = relative.split(".swf/", 1)[0]
    if not swf_path.lower().endswith(".swf"):
        swf_path = swf_path + ".swf"
    name = Path(swf_path).name
    candidates = list(ASSETS.rglob(name)) + list(MODS.rglob(name))
    candidates = [path for path in candidates if path.is_file()]
    if not candidates:
        return None
    return sorted(candidates, key=source_rank)[0]


def symbol_ids(swf) -> dict[str, int]:
    return {name: tag_id for tag_id, name in swf.symbols()}


def bitmap_tag(swf, tag_id: int):
    for tag in swf.tags:
        if tag.code in BITMAP_TAGS and len(tag.payload) >= 2:
            if struct.unpack_from("<H", tag.payload, 0)[0] == tag_id:
                return tag
    return None


def decode_bitmap(swf, tag) -> dict:
    if tag.code == 35:
        _, offset = struct.unpack_from("<HI", tag.payload, 0)
        jpeg = tag.payload[6:6 + offset]
        alpha = zlib.decompress(tag.payload[6 + offset:])
        from extract_assets import jpeg_size
        width, height = jpeg_size(jpeg)
        if len(alpha) != width * height:
            raise ValueError(f"alpha {len(alpha)} != {width}x{height}")
        return {"kind": "jpeg3", "width": width, "height": height, "jpeg": jpeg, "alpha": png_alpha(width, height, alpha)}
    if tag.code == 21:
        jpeg = tag.payload[2:]
        from extract_assets import jpeg_size
        width, height = jpeg_size(jpeg)
        return {"kind": "jpeg2", "width": width, "height": height, "jpeg": jpeg}
    if tag.code == 6:
        jpeg = merge_tables(jpeg_tables(swf.tags), tag.payload[2:])
        from extract_assets import jpeg_size
        width, height = jpeg_size(jpeg)
        return {"kind": "jpeg", "width": width, "height": height, "jpeg": jpeg}
    width, height, pixels = decode_lossless(tag.payload, tag.code == 36)
    if tag.code == 36:
        return {"kind": "png", "width": width, "height": height, "png": png_rgba(width, height, pixels)}
    return {"kind": "png", "width": width, "height": height, "png": png_rgba(width, height, pixels)}


def export_symbol(swf, symbol: str, target: Path) -> dict | None:
    ids = symbol_ids(swf)
    tag_id = ids.get(symbol)
    if tag_id is None:
        return None
    tag = bitmap_tag(swf, tag_id)
    if tag is None:
        return {"symbol": symbol, "tag_id": tag_id, "status": "needs_render"}
    data = decode_bitmap(swf, tag)
    stem = sanitize(symbol)
    target.mkdir(parents=True, exist_ok=True)
    files = []
    if "jpeg" in data:
        (target / f"{stem}.jpg").write_bytes(data["jpeg"])
        files.append(f"{stem}.jpg")
    if "alpha" in data:
        (target / f"{stem}.alpha.png").write_bytes(data["alpha"])
        files.append(f"{stem}.alpha.png")
    if "png" in data:
        (target / f"{stem}.png").write_bytes(data["png"])
        files.append(f"{stem}.png")
    return {
        "symbol": symbol,
        "tag_id": tag_id,
        "status": "extracted",
        "kind": data["kind"],
        "width": data["width"],
        "height": data["height"],
        "files": files,
    }


def load_swf(relative: str):
    path = resolve_swf(relative)
    if path is None:
        return None, None
    return path, read_swf(path)
