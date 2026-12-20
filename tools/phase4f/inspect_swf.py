#!/usr/bin/env python3
import argparse
import hashlib
import json
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "extract"))

from swf import TAG_NAMES, iter_tags, parse_name_table, read_swf  # noqa: E402

SHAPE_TAGS = {2, 22, 32, 83, 84}
BITMAP_TAGS = {6, 20, 21, 35, 36}


def read_u30(data, offset):
    result = 0
    shift = 0
    while True:
        byte = data[offset]
        offset += 1
        result |= (byte & 0x7F) << shift
        if not byte & 0x80:
            return result, offset
        shift += 7


def skip_u30_array(data, offset):
    count, offset = read_u30(data, offset)
    for _ in range(count):
        _, offset = read_u30(data, offset)
    return offset


def parse_abc(payload):
    if len(payload) < 4:
        return {"name": None, "strings": [], "multinames": [], "classes": []}
    name_end = payload.find(b"\0", 4)
    abc_name = payload[4:name_end].decode("utf-8", "replace") if name_end >= 0 else None
    data = payload[name_end + 1:] if name_end >= 0 else payload[4:]
    if len(data) < 4:
        return {"name": abc_name, "strings": [], "multinames": [], "classes": []}
    offset = 4
    int_count, offset = read_u30(data, offset)
    for _ in range(max(0, int_count - 1)):
        _, offset = read_u30(data, offset)
    uint_count, offset = read_u30(data, offset)
    for _ in range(max(0, uint_count - 1)):
        _, offset = read_u30(data, offset)
    double_count, offset = read_u30(data, offset)
    offset += max(0, double_count - 1) * 8
    string_count, offset = read_u30(data, offset)
    strings = [""]
    for _ in range(max(0, string_count - 1)):
        length, offset = read_u30(data, offset)
        strings.append(data[offset:offset + length].decode("utf-8", "replace"))
        offset += length
    namespace_count, offset = read_u30(data, offset)
    namespaces = [None]
    for _ in range(max(0, namespace_count - 1)):
        kind = data[offset]
        offset += 1
        index, offset = read_u30(data, offset)
        namespaces.append(strings[index] if index < len(strings) else "")
    offset = skip_u30_array(data, offset)
    multiname_count, offset = read_u30(data, offset)
    multinames = [None]
    for _ in range(max(0, multiname_count - 1)):
        kind = data[offset]
        offset += 1
        if kind in (0x07, 0x0D):
            ns, offset = read_u30(data, offset)
            name, offset = read_u30(data, offset)
            ns_name = namespaces[ns] if ns < len(namespaces) else None
            value = strings[name] if name < len(strings) else ""
            multinames.append((ns_name, value))
        elif kind in (0x09, 0x0E):
            _, offset = read_u30(data, offset)
            _, offset = read_u30(data, offset)
        elif kind in (0x0F, 0x10, 0x1B, 0x1C, 0x1D, 0x1E):
            _, offset = read_u30(data, offset)
            if kind in (0x1B, 0x1C):
                _, offset = read_u30(data, offset)
        elif kind in (0x11, 0x12, 0x13, 0x14):
            pass
        elif kind in (0x1F, 0x20):
            _, offset = read_u30(data, offset)
            _, offset = skip_u30_array(data, offset)
        else:
            break
    method_count, offset = read_u30(data, offset)
    for _ in range(method_count):
        param_count, offset = read_u30(data, offset)
        _, offset = read_u30(data, offset)
        for _ in range(param_count):
            _, offset = read_u30(data, offset)
        _, offset = read_u30(data, offset)
        flags = data[offset]
        offset += 1
        if flags & 0x08:
            optional_count, offset = read_u30(data, offset)
            for _ in range(optional_count):
                _, offset = read_u30(data, offset)
                offset += 1
        if flags & 0x80:
            for _ in range(param_count):
                _, offset = read_u30(data, offset)
    metadata_count, offset = read_u30(data, offset)
    for _ in range(metadata_count):
        _, offset = read_u30(data, offset)
        item_count, offset = read_u30(data, offset)
        for _ in range(item_count):
            _, offset = read_u30(data, offset)
            _, offset = read_u30(data, offset)
    class_count, offset = read_u30(data, offset)
    classes = []
    for _ in range(class_count):
        name_index, offset = read_u30(data, offset)
        entry = multinames[name_index] if name_index < len(multinames) else None
        if entry and entry[1]:
            classes.append(f"{entry[0]}::{entry[1]}" if entry[0] else entry[1])
        _, offset = read_u30(data, offset)
        flags = data[offset]
        offset += 1
        if flags & 0x08:
            _, offset = read_u30(data, offset)
        interface_count, offset = read_u30(data, offset)
        for _ in range(interface_count):
            _, offset = read_u30(data, offset)
        _, offset = read_u30(data, offset)
        trait_count, offset = read_u30(data, offset)
        for _ in range(trait_count):
            _, offset = read_u30(data, offset)
            kind = data[offset]
            offset += 1
            form = kind & 0x0F
            if form in (0, 6):
                _, offset = read_u30(data, offset)
                _, offset = read_u30(data, offset)
                vindex, offset = read_u30(data, offset)
                if vindex:
                    offset += 1
                    _, offset = read_u30(data, offset)
            elif form in (1, 2, 3, 5):
                _, offset = read_u30(data, offset)
                _, offset = read_u30(data, offset)
            elif form == 4:
                _, offset = read_u30(data, offset)
                _, offset = read_u30(data, offset)
            if kind & 0x40:
                metadata_count, offset = read_u30(data, offset)
                for _ in range(metadata_count):
                    _, offset = read_u30(data, offset)
    return {
        "name": abc_name,
        "strings": [value for value in strings if value],
        "multinames": [f"{ns}::{name}" if ns else name for ns, name in multinames[1:] if name],
        "classes": classes,
    }


def header_info(path):
    raw = path.read_bytes()
    signature = raw[:3].decode("ascii", "replace")
    version = raw[3]
    if signature == "CWS":
        import zlib
        body = zlib.decompress(raw[8:])
    elif signature == "ZWS":
        import lzma
        body = lzma.decompress(raw[12:], format=lzma.FORMAT_ALONE)
    else:
        body = raw[8:]
    nbits = body[0] >> 3
    rect_size = (5 + nbits * 4 + 7) // 8
    bits = int.from_bytes(body[:rect_size], "big")
    shift = rect_size * 8 - 5
    values = []
    for _ in range(4):
        shift -= nbits
        values.append((bits >> shift) & ((1 << nbits) - 1))
    xmin, xmax, ymin, ymax = values
    fps_raw, frames = struct.unpack_from("<HH", body, rect_size)
    return {
        "signature": signature,
        "version": version,
        "declared_length": struct.unpack_from("<I", raw, 4)[0],
        "width": (xmax - xmin) / 20.0,
        "height": (ymax - ymin) / 20.0,
        "fps": fps_raw / 256.0,
        "frames": frames,
    }


def inspect(path):
    swf = read_swf(path)
    info = header_info(path)
    sprites = []
    shapes = []
    bitmaps = []
    abcs = []
    export_tags = []
    for tag in swf.tags:
        if tag.code == 39 and len(tag.payload) >= 4:
            sprite_id, frame_count = struct.unpack_from("<HH", tag.payload, 0)
            sprites.append({"id": sprite_id, "frames": frame_count})
        elif tag.code in SHAPE_TAGS and len(tag.payload) >= 2:
            shapes.append(struct.unpack_from("<H", tag.payload, 0)[0])
        elif tag.code in BITMAP_TAGS and len(tag.payload) >= 2:
            bitmaps.append(struct.unpack_from("<H", tag.payload, 0)[0])
        elif tag.code == 82:
            abcs.append(parse_abc(tag.payload))
        elif tag.code in (56, 76):
            export_tags.extend(parse_name_table(tag.payload))
    result = {
        "path": str(path),
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "size": path.stat().st_size,
        "header": info,
        "tag_counts": swf.tag_counts(),
        "symbols": [{"id": tag_id, "name": name} for tag_id, name in export_tags],
        "define_sprite": sprites,
        "define_shape": shapes,
        "define_bits": bitmaps,
        "abc": [{"name": abc["name"], "classes": abc["classes"], "strings": abc["strings"][:2000]} for abc in abcs],
    }
    return result


def main():
    parser = argparse.ArgumentParser(description="Inspeccion estructural de SWF sin ejecutar bytecode")
    parser.add_argument("files", nargs="+")
    parser.add_argument("--output", default=None)
    args = parser.parse_args()
    results = [inspect(Path(name)) for name in args.files]
    text = json.dumps(results, indent=1, ensure_ascii=False)
    if args.output:
        Path(args.output).write_text(text + "\n", encoding="utf-8")
        print(f"{args.output}: {len(results)} SWF")
    else:
        print(text)


if __name__ == "__main__":
    main()
