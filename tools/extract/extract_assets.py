from __future__ import annotations

import json
import struct
import sys
import zlib
from pathlib import Path

from swf import read_swf

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "build" / "generated"
TARGET = ROOT / "android-native" / "app" / "src" / "main" / "assets" / "extracted"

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


def png_chunk(kind: bytes, data: bytes) -> bytes:
    return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)


def png_rgba(width: int, height: int, pixels: bytes) -> bytes:
    stride = width * 4
    raw = b"".join(b"\x00" + pixels[y * stride:(y + 1) * stride] for y in range(height))
    header = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + png_chunk(b"IHDR", header) + png_chunk(b"IDAT", zlib.compress(raw, 9)) + png_chunk(b"IEND", b"")


def png_gray(width: int, height: int, pixels: bytes) -> bytes:
    raw = b"".join(b"\x00" + pixels[y * width:(y + 1) * width] for y in range(height))
    header = struct.pack(">IIBBBBB", width, height, 8, 0, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + png_chunk(b"IHDR", header) + png_chunk(b"IDAT", zlib.compress(raw, 9)) + png_chunk(b"IEND", b"")


def sanitize(name: str) -> str:
    return "".join(ch if ch.isalnum() or ch in "-_." else "_" for ch in name)


def source_rank(path: str) -> tuple[int, int, str]:
    for index, token in enumerate(PRECEDENCE):
        if token in path:
            return (index, len(path), path)
    return (len(PRECEDENCE), len(path), path)


def decode_lossless(payload: bytes, alpha: bool) -> tuple[int, int, bytes]:
    _, fmt, width, height = struct.unpack_from("<HBHH", payload, 0)
    offset = 7
    count = 0
    if fmt == 3:
        count = payload[offset] + 1
        offset += 1
    data = zlib.decompress(payload[offset:])
    if fmt == 3:
        entry = 4 if alpha else 3
        palette = data[:count * entry]
        pixels = data[count * entry:]
        stride = (width + 3) & ~3
        out = bytearray()
        for y in range(height):
            for x in range(width):
                index = pixels[y * stride + x]
                if alpha:
                    a, r, g, b = palette[index * 4:index * 4 + 4]
                else:
                    r, g, b = palette[index * 3:index * 3 + 3]
                    a = 255
                out += bytes((r, g, b, a))
        return width, height, bytes(out)
    if fmt == 5:
        out = bytearray()
        for i in range(0, len(data), 4):
            if alpha:
                a, r, g, b = data[i:i + 4]
                if a and a != 255:
                    r = min(255, r * 255 // a)
                    g = min(255, g * 255 // a)
                    b = min(255, b * 255 // a)
            else:
                r, g, b = data[i + 1:i + 4]
                a = 255
            out += bytes((r, g, b, a))
        return width, height, bytes(out)
    if fmt == 4:
        stride = (width * 2 + 3) & ~3
        out = bytearray()
        for y in range(height):
            for x in range(width):
                value = struct.unpack_from("<H", data, y * stride + x * 2)[0]
                r = (value >> 10) & 0x1F
                g = (value >> 5) & 0x1F
                b = value & 0x1F
                out += bytes((r * 255 // 31, g * 255 // 31, b * 255 // 31, 255))
        return width, height, bytes(out)
    raise ValueError(f"lossless format {fmt} unsupported")


def jpeg_size(data: bytes) -> tuple[int, int]:
    offset = 2
    while offset + 9 < len(data):
        if data[offset] != 0xFF:
            offset += 1
            continue
        marker = data[offset + 1]
        if marker in (0xC0, 0xC1, 0xC2, 0xC3):
            height, width = struct.unpack_from(">HH", data, offset + 5)
            return width, height
        if marker in (0xD8, 0xD9) or 0xD0 <= marker <= 0xD7:
            offset += 2
        else:
            length = struct.unpack_from(">H", data, offset + 2)[0]
            offset += 2 + length
    raise ValueError("JPEG dimensions not found")


def jpeg_tables(tags) -> bytes:
    for tag in tags:
        if tag.code == 8:
            return tag.payload
    return b""


def merge_tables(tables: bytes, jpeg: bytes) -> bytes:
    if tables.startswith(b"\xff\xd8") and jpeg.startswith(b"\xff\xd8"):
        return tables[:-2] + jpeg[2:]
    return tables + jpeg


def main() -> int:
    catalog = json.loads((OUT / "catalog.json").read_text())
    symbols = json.loads((OUT / "symbols.json").read_text())
    by_file: dict[str, list[dict]] = {Path(path).name: entries for path, entries in symbols.items()}
    files_by_name: dict[str, list[str]] = {}
    for path in symbols:
        files_by_name.setdefault(Path(path).name, []).append(path)
    for name in files_by_name:
        files_by_name[name].sort(key=source_rank)
    TARGET.mkdir(parents=True, exist_ok=True)
    manifest = []
    counts = {"extracted": 0, "needs_render": 0, "missing": 0, "error": 0}
    cache = {}
    for entry in catalog["references"]:
        if entry["priority"] != "mvp":
            continue
        swf_name = entry["swf"]
        symbol = entry["symbol"]
        candidates = [e for e in by_file.get(swf_name, []) if e["name"] == symbol]
        if not candidates and entry["status"] == "present_stem":
            base = symbol.split(":")[0].split(".")[0]
            candidates = [e for e in by_file.get(swf_name, []) if e["name"].split(":")[0].split(".")[0] == base]
        target_id = candidates[0]["id"] if candidates else None
        source_path = files_by_name[swf_name][0] if files_by_name.get(swf_name) else None
        record = {"swf": swf_name, "symbol": symbol, "source": source_path, "tag_id": target_id}
        if source_path is None or target_id is None:
            record["status"] = "missing"
            counts["missing"] += 1
            manifest.append(record)
            continue
        if source_path not in cache:
            cache[source_path] = read_swf(ROOT / source_path)
        swf = cache[source_path]
        tag = next((t for t in swf.tags if t.code in BITMAP_TAGS and len(t.payload) >= 2 and struct.unpack_from("<H", t.payload, 0)[0] == target_id), None)
        if tag is None:
            record["status"] = "needs_render"
            counts["needs_render"] += 1
            manifest.append(record)
            continue
        try:
            stem = sanitize(symbol)
            if tag.code == 35:
                _, offset = struct.unpack_from("<HI", tag.payload, 0)
                jpeg = tag.payload[6:6 + offset]
                alpha = zlib.decompress(tag.payload[6 + offset:])
                (TARGET / f"{stem}.jpg").write_bytes(jpeg)
                width, height = jpeg_size(jpeg)
                if len(alpha) != width * height:
                    raise ValueError(f"alpha {len(alpha)} != {width}x{height}")
                (TARGET / f"{stem}.alpha.png").write_bytes(png_gray(width, height, alpha))
                record.update({"status": "extracted", "kind": "jpeg3", "width": width, "height": height, "files": [f"{stem}.jpg", f"{stem}.alpha.png"]})
            elif tag.code == 21:
                jpeg = tag.payload[2:]
                (TARGET / f"{stem}.jpg").write_bytes(jpeg)
                record.update({"status": "extracted", "kind": "jpeg2", "files": [f"{stem}.jpg"]})
            elif tag.code == 6:
                jpeg = merge_tables(jpeg_tables(swf.tags), tag.payload[2:])
                (TARGET / f"{stem}.jpg").write_bytes(jpeg)
                record.update({"status": "extracted", "kind": "jpeg", "files": [f"{stem}.jpg"]})
            else:
                width, height, pixels = decode_lossless(tag.payload, tag.code == 36)
                (TARGET / f"{stem}.png").write_bytes(png_rgba(width, height, pixels))
                record.update({"status": "extracted", "kind": "png", "width": width, "height": height, "files": [f"{stem}.png"]})
            counts["extracted"] += 1
        except Exception as exc:
            record.update({"status": "error", "error": str(exc)})
            counts["error"] += 1
        manifest.append(record)
    (TARGET / "manifest.json").write_text(json.dumps(manifest, indent=1))
    print(json.dumps(counts, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
