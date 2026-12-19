from __future__ import annotations

import hashlib
import lzma
import struct
import zlib
from dataclasses import dataclass
from pathlib import Path

TAG_NAMES = {
    0: "End",
    1: "ShowFrame",
    2: "DefineShape",
    4: "PlaceObject",
    5: "RemoveObject",
    6: "DefineBits",
    7: "DefineButton",
    8: "JPEGTables",
    9: "SetBackgroundColor",
    10: "DefineFont",
    11: "DefineText",
    12: "DoAction",
    13: "DefineFontInfo",
    14: "DefineSound",
    15: "StartSound",
    17: "DefineButtonSound",
    18: "SoundStreamHead",
    19: "SoundStreamBlock",
    20: "DefineBitsLossless",
    21: "DefineBitsJPEG2",
    22: "DefineShape2",
    23: "DefineButtonCxform",
    24: "Protect",
    26: "PlaceObject2",
    28: "RemoveObject2",
    32: "DefineShape3",
    33: "DefineText2",
    34: "DefineButton2",
    35: "DefineBitsJPEG3",
    36: "DefineBitsLossless2",
    37: "DefineEditText",
    39: "DefineSprite",
    43: "FrameLabel",
    45: "SoundStreamHead2",
    46: "DefineMorphShape",
    48: "DefineFont2",
    56: "ExportAssets",
    57: "ImportAssets",
    58: "EnableDebugger",
    59: "DoInitAction",
    60: "DefineVideoStream",
    61: "VideoFrame",
    62: "DefineFontInfo2",
    64: "EnableDebugger2",
    65: "ScriptLimits",
    66: "SetTabIndex",
    69: "FileAttributes",
    70: "PlaceObject3",
    71: "ImportAssets2",
    73: "DefineFontAlignZones",
    74: "CSMTextSettings",
    75: "DefineFont3",
    76: "SymbolClass",
    77: "Metadata",
    78: "DefineScalingGrid",
    82: "DoABC",
    83: "DefineShape4",
    84: "DefineMorphShape2",
    86: "DefineSceneAndFrameLabelData",
    87: "DefineBinaryData",
    88: "DefineFontName",
    89: "StartSound2",
    91: "DefineFont4",
    93: "EnableTelemetry",
}


@dataclass(frozen=True)
class Tag:
    code: int
    payload: bytes


@dataclass
class Swf:
    path: Path
    signature: str
    version: int
    fps: float
    frames: int
    tags: list[Tag]
    size: int
    sha256: str

    def walk(self):
        yield from walk_tags(self.tags)

    def tag_counts(self) -> dict[str, int]:
        counts: dict[str, int] = {}
        for tag in self.walk():
            name = TAG_NAMES.get(tag.code, str(tag.code))
            counts[name] = counts.get(name, 0) + 1
        return dict(sorted(counts.items()))

    def symbols(self) -> list[tuple[int, str]]:
        found: list[tuple[int, str]] = []
        for tag in self.tags:
            if tag.code == 76:
                found.extend(parse_name_table(tag.payload))
            elif tag.code == 56:
                found.extend(parse_name_table(tag.payload))
        return found


def _decompress(raw: bytes) -> bytes:
    signature = raw[:3]
    if signature == b"FWS":
        return raw[8:]
    if signature == b"CWS":
        return zlib.decompress(raw[8:])
    if signature == b"ZWS":
        return lzma.decompress(raw[12:], format=lzma.FORMAT_ALONE)
    raise ValueError("not a SWF file")


def _header_end(body: bytes) -> int:
    nbits = body[0] >> 3
    return (5 + nbits * 4 + 7) // 8


def iter_tags(data: bytes):
    offset = 0
    while offset + 2 <= len(data):
        header = struct.unpack_from("<H", data, offset)[0]
        offset += 2
        code = header >> 6
        length = header & 0x3F
        if length == 0x3F:
            if offset + 4 > len(data):
                return
            length = struct.unpack_from("<I", data, offset)[0]
            offset += 4
        payload = data[offset:offset + length]
        offset += length
        yield Tag(code, payload)
        if code == 0:
            return


def walk_tags(tags: list[Tag]):
    for tag in tags:
        yield tag
        if tag.code == 39 and len(tag.payload) >= 4:
            yield from walk_tags(list(iter_tags(tag.payload[4:])))


def parse_name_table(payload: bytes) -> list[tuple[int, str]]:
    if len(payload) < 2:
        return []
    count = struct.unpack_from("<H", payload, 0)[0]
    offset = 2
    names: list[tuple[int, str]] = []
    for _ in range(count):
        if offset + 2 > len(payload):
            break
        tag_id = struct.unpack_from("<H", payload, offset)[0]
        offset += 2
        end = payload.find(b"\0", offset)
        if end < 0:
            break
        names.append((tag_id, payload[offset:end].decode("utf-8", "replace")))
        offset = end + 1
    return names


def character_ids(tags: list[Tag]) -> set[int]:
    ids: set[int] = set()
    for tag in tags:
        if tag.code in (2, 6, 10, 11, 14, 20, 21, 22, 32, 33, 35, 36, 37, 39, 46, 48, 60, 75, 83, 84, 87, 91):
            if len(tag.payload) >= 2:
                ids.add(struct.unpack_from("<H", tag.payload, 0)[0])
    return ids


def read_swf(path: Path) -> Swf:
    raw = path.read_bytes()
    body = _decompress(raw)
    end = _header_end(body)
    fps_raw = struct.unpack_from("<H", body, end)[0]
    frames = struct.unpack_from("<H", body, end + 2)[0]
    tags = list(iter_tags(body[end + 4:]))
    return Swf(
        path=path,
        signature=raw[:3].decode("ascii"),
        version=raw[3],
        fps=fps_raw / 256.0,
        frames=frames,
        tags=tags,
        size=len(raw),
        sha256=hashlib.sha256(raw).hexdigest(),
    )
