from __future__ import annotations

import io
import math
import struct
import zlib
from dataclasses import dataclass, field
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw

from swf import read_swf

TWIPS = 20.0
MAX_DEPTH = 12
MAX_FRAMES = 1000
MAX_TAGS = 200000
MAX_PIXELS = 4096 * 4096


class Bits:
    def __init__(self, data: bytes, offset: int = 0):
        self.data = data
        self.byte = offset
        self.bit = 0

    def align(self) -> None:
        if self.bit:
            self.bit = 0
            self.byte += 1

    def u8(self) -> int:
        self.align()
        value = self.data[self.byte]
        self.byte += 1
        return value

    def u16(self) -> int:
        self.align()
        value = struct.unpack_from("<H", self.data, self.byte)[0]
        self.byte += 2
        return value

    def u32(self) -> int:
        self.align()
        value = struct.unpack_from("<I", self.data, self.byte)[0]
        self.byte += 4
        return value

    def ub(self, count: int) -> int:
        value = 0
        for _ in range(count):
            if self.byte >= len(self.data):
                raise EOFError
            value = (value << 1) | ((self.data[self.byte] >> (7 - self.bit)) & 1)
            self.bit += 1
            if self.bit == 8:
                self.bit = 0
                self.byte += 1
        return value

    def sb(self, count: int) -> int:
        if count == 0:
            return 0
        value = self.ub(count)
        if value & (1 << (count - 1)):
            value -= 1 << count
        return value

    def fixed(self) -> float:
        return self.sb(16) / 65536.0


def read_rect(bits: Bits) -> tuple[float, float, float, float]:
    nbits = bits.ub(5)
    values = [bits.sb(nbits) for _ in range(4)]
    bits.align()
    return values[0] / TWIPS, values[2] / TWIPS, values[1] / TWIPS, values[3] / TWIPS


@dataclass(frozen=True)
class Matrix:
    a: float = 1.0
    b: float = 0.0
    c: float = 0.0
    d: float = 1.0
    tx: float = 0.0
    ty: float = 0.0

    def multiply(self, other: "Matrix") -> "Matrix":
        return Matrix(
            self.a * other.a + self.c * other.b,
            self.b * other.a + self.d * other.b,
            self.a * other.c + self.c * other.d,
            self.b * other.c + self.d * other.d,
            self.a * other.tx + self.c * other.ty + self.tx,
            self.b * other.tx + self.d * other.ty + self.ty,
        )

    def apply(self, x: float, y: float) -> tuple[float, float]:
        return self.a * x + self.c * y + self.tx, self.b * x + self.d * y + self.ty

    def inverse(self) -> "Matrix":
        det = self.a * self.d - self.b * self.c
        if abs(det) < 1e-9:
            return Matrix()
        ia = self.d / det
        ib = -self.b / det
        ic = -self.c / det
        id_ = self.a / det
        return Matrix(ia, ib, ic, id_, -(ia * self.tx + ic * self.ty), -(ib * self.tx + id_ * self.ty))


def read_matrix(bits: Bits) -> Matrix:
    a = d = 1.0
    b = c = 0.0
    if bits.ub(1):
        nbits = bits.ub(5)
        a = bits.sb(nbits) / 65536.0
        d = bits.sb(nbits) / 65536.0
    if bits.ub(1):
        nbits = bits.ub(5)
        b = bits.sb(nbits) / 65536.0
        c = bits.sb(nbits) / 65536.0
    nbits = bits.ub(5)
    tx = bits.sb(nbits) / TWIPS
    ty = bits.sb(nbits) / TWIPS
    bits.align()
    return Matrix(a, b, c, d, tx, ty)


@dataclass(frozen=True)
class ColorTransform:
    mult_r: float = 1.0
    mult_g: float = 1.0
    mult_b: float = 1.0
    mult_a: float = 1.0
    add_r: int = 0
    add_g: int = 0
    add_b: int = 0
    add_a: int = 0

    def multiply(self, other: "ColorTransform") -> "ColorTransform":
        return ColorTransform(
            self.mult_r * other.mult_r,
            self.mult_g * other.mult_g,
            self.mult_b * other.mult_b,
            self.mult_a * other.mult_a,
            int(self.add_r * other.mult_r + other.add_r),
            int(self.add_g * other.mult_g + other.add_g),
            int(self.add_b * other.mult_b + other.add_b),
            int(self.add_a * other.mult_a + other.add_a),
        )

    def is_identity(self) -> bool:
        return (
            self.mult_r == 1 and self.mult_g == 1 and self.mult_b == 1 and self.mult_a == 1
            and self.add_r == 0 and self.add_g == 0 and self.add_b == 0 and self.add_a == 0
        )


def read_cxform(bits: Bits, alpha: bool) -> ColorTransform:
    has_add = bits.ub(1)
    has_mult = bits.ub(1)
    nbits = bits.ub(4)
    mult = [1.0, 1.0, 1.0, 1.0]
    add = [0, 0, 0, 0]
    channels = 4 if alpha else 3
    if has_mult:
        for index in range(channels):
            mult[index] = bits.sb(nbits) / 256.0
    if has_add:
        for index in range(channels):
            add[index] = bits.sb(nbits)
    bits.align()
    return ColorTransform(mult[0], mult[1], mult[2], mult[3], add[0], add[1], add[2], add[3])


@dataclass
class FillStyle:
    kind: str
    color: tuple[int, int, int, int] | None = None
    matrix: Matrix | None = None
    gradient: list[tuple[int, tuple[int, int, int, int]]] | None = None
    bitmap_id: int | None = None
    focal: float = 0.0
    repeat: bool = False


@dataclass
class LineStyle:
    width: float
    color: tuple[int, int, int, int]


@dataclass
class ShapePath:
    fill: int
    points: list[tuple[float, float]]


@dataclass
class ShapeLine:
    style: int
    points: list[tuple[float, float]]


@dataclass
class Shape:
    bounds: tuple[float, float, float, float]
    fills: dict[int, FillStyle]
    lines: dict[int, LineStyle]
    paths: list[ShapePath]
    line_paths: list[ShapeLine] = field(default_factory=list)


def read_color(bits: Bits, alpha: bool) -> tuple[int, int, int, int]:
    r = bits.u8()
    g = bits.u8()
    b = bits.u8()
    a = bits.u8() if alpha else 255
    return (r, g, b, a)


def read_fill_style(bits: Bits, alpha: bool) -> FillStyle:
    kind = bits.u8()
    if kind == 0x00:
        return FillStyle("solid", color=read_color(bits, alpha))
    if kind in (0x10, 0x12, 0x13):
        matrix = read_matrix(bits)
        header = bits.u8()
        num = header & 0x0F
        records = []
        for _ in range(num):
            ratio = bits.u8()
            records.append((ratio, read_color(bits, alpha)))
        focal = bits.fixed() if kind == 0x13 else 0.0
        return FillStyle("gradient", matrix=matrix, gradient=records, focal=focal)
    if kind in (0x40, 0x41, 0x42, 0x43):
        bitmap_id = bits.u16()
        matrix = read_matrix(bits)
        return FillStyle("bitmap", matrix=matrix, bitmap_id=bitmap_id, repeat=kind in (0x40, 0x42))
    raise ValueError(f"fill style {kind}")


def read_fill_styles(bits: Bits, alpha: bool, version: int) -> dict[int, FillStyle]:
    count = bits.u8()
    if count == 0xFF and version > 0:
        count = bits.u16()
    styles: dict[int, FillStyle] = {}
    for index in range(1, count + 1):
        styles[index] = read_fill_style(bits, alpha)
    return styles


def read_line_styles(bits: Bits, alpha: bool, version: int) -> dict[int, LineStyle]:
    count = bits.u8()
    if count == 0xFF and version > 0:
        count = bits.u16()
    styles: dict[int, LineStyle] = {}
    for index in range(1, count + 1):
        width = bits.u16() / TWIPS
        if version == 4:
            bits.ub(2)
            join_style = bits.ub(2)
            has_fill = bits.ub(1)
            bits.ub(1)
            bits.ub(1)
            bits.ub(1)
            bits.ub(5)
            bits.ub(1)
            bits.ub(2)
            if has_fill:
                fill = read_fill_style(bits, True)
                color = fill.color or (0, 0, 0, 255)
            else:
                color = read_color(bits, True)
            if join_style == 2:
                bits.u16()
            styles[index] = LineStyle(width, color)
        else:
            styles[index] = LineStyle(width, read_color(bits, alpha))
    return styles


def read_shape(payload: bytes, code: int) -> Shape:
    bits = Bits(payload)
    bits.u16()
    bounds = read_rect(bits)
    if code == 83:
        read_rect(bits)
        bits.ub(8)
    alpha = code in (32, 83)
    version = {2: 1, 22: 2, 32: 3, 83: 4}[code]
    fills = read_fill_styles(bits, alpha, version)
    lines = read_line_styles(bits, alpha, version)
    n_fill = bits.ub(4)
    n_line = bits.ub(4)
    x = y = 0.0
    active0 = active1 = active_line = 0
    contours: dict[int, list[dict]] = {}
    current: dict[int, int | None] = {}
    line_contours: dict[int, list[list[tuple[float, float]]]] = {}
    current_line: dict[int, int | None] = {}

    def start(fill: int, px: float, py: float, reverse: bool) -> None:
        if fill <= 0:
            return
        contours.setdefault(fill, []).append({"points": [(px, py)], "reverse": reverse})
        current[fill] = len(contours[fill]) - 1

    def add(fill: int, px: float, py: float) -> None:
        if fill <= 0:
            return
        index = current.get(fill)
        if index is None:
            start(fill, px, py, False)
            return
        contours[fill][index]["points"].append((px, py))

    def add_line(style: int, px: float, py: float) -> None:
        if style <= 0:
            return
        index = current_line.get(style)
        if index is None:
            line_contours.setdefault(style, []).append([(px, py)])
            current_line[style] = len(line_contours[style]) - 1
            return
        line_contours[style][index].append((px, py))

    while True:
        if bits.ub(1) == 0:
            flags = bits.ub(5)
            if flags == 0:
                break
            new_styles = flags & 0x10
            line_style = flags & 0x08
            fill1 = flags & 0x04
            fill0 = flags & 0x02
            move = flags & 0x01
            if move:
                nbits = bits.ub(5)
                x += bits.sb(nbits) / TWIPS
                y += bits.sb(nbits) / TWIPS
                current.clear()
                current_line.clear()
            if fill0:
                active0 = bits.ub(n_fill)
            if fill1:
                active1 = bits.ub(n_fill)
            if line_style:
                active_line = bits.ub(n_line)
            if new_styles:
                fills = read_fill_styles(bits, alpha, version)
                lines = read_line_styles(bits, alpha, version)
                n_fill = bits.ub(4)
                n_line = bits.ub(4)
        else:
            straight = bits.ub(1)
            nbits = bits.ub(4) + 2
            if straight:
                if bits.ub(1):
                    dx = bits.sb(nbits) / TWIPS
                    dy = bits.sb(nbits) / TWIPS
                elif bits.ub(1):
                    dx = 0.0
                    dy = bits.sb(nbits) / TWIPS
                else:
                    dx = bits.sb(nbits) / TWIPS
                    dy = 0.0
                nx, ny = x + dx, y + dy
                for fill in (active0, active1):
                    if fill:
                        add(fill, x, y)
                        add(fill, nx, ny)
                add_line(active_line, x, y)
                add_line(active_line, nx, ny)
                x, y = nx, ny
            else:
                cx = x + bits.sb(nbits) / TWIPS
                cy = y + bits.sb(nbits) / TWIPS
                ax = cx + bits.sb(nbits) / TWIPS
                ay = cy + bits.sb(nbits) / TWIPS
                steps = 8
                points = []
                for step in range(1, steps + 1):
                    t = step / steps
                    px = (1 - t) ** 2 * x + 2 * (1 - t) * t * cx + t * t * ax
                    py = (1 - t) ** 2 * y + 2 * (1 - t) * t * cy + t * t * ay
                    points.append((px, py))
                if active0:
                    add(active0, x, y)
                    for px, py in points:
                        add(active0, px, py)
                if active1:
                    for px, py in reversed(points):
                        add(active1, px, py)
                    add(active1, x, y)
                add_line(active_line, x, y)
                for px, py in points:
                    add_line(active_line, px, py)
                x, y = ax, ay
    paths = []
    for fill, entries in contours.items():
        for entry in entries:
            points = entry["points"]
            if len(points) >= 3:
                paths.append(ShapePath(fill, points[::-1] if entry["reverse"] else points))
    line_paths = [ShapeLine(style, points) for style, entries in line_contours.items() for points in entries if len(points) >= 2]
    return Shape(bounds, fills, lines, paths, line_paths)


@dataclass
class DisplayEntry:
    depth: int
    character: int | None
    matrix: Matrix
    color: ColorTransform
    ratio: int = 0
    clip_depth: int = 0
    name: str | None = None


@dataclass
class Sprite:
    frames: list[list[DisplayEntry]]


@dataclass
class Document:
    path: Path
    sha256: str
    bitmaps: dict[int, Image.Image] = field(default_factory=dict)
    shapes: dict[int, Shape] = field(default_factory=dict)
    sprites: dict[int, Sprite] = field(default_factory=dict)
    morphs: set[int] = field(default_factory=set)
    texts: set[int] = field(default_factory=set)
    names: dict[int, str] = field(default_factory=dict)
    errors: list[str] = field(default_factory=list)


def decode_bitmap(tag, jpeg_tables_data: bytes = b"") -> Image.Image | None:
    payload = tag.payload
    if tag.code == 35:
        _, offset = struct.unpack_from("<HI", payload, 0)
        jpeg = payload[6:6 + offset]
        alpha = zlib.decompress(payload[6 + offset:])
        base = Image.open(io.BytesIO(jpeg)).convert("RGBA")
        mask = Image.frombytes("L", base.size, alpha)
        base.putalpha(mask)
        return base
    if tag.code == 21:
        return Image.open(io.BytesIO(payload[2:])).convert("RGBA")
    if tag.code == 6:
        jpeg = payload[2:]
        if jpeg_tables_data:
            if jpeg_tables_data.startswith(b"\xff\xd8") and jpeg.startswith(b"\xff\xd8"):
                jpeg = jpeg_tables_data[:-2] + jpeg[2:]
            else:
                jpeg = jpeg_tables_data + jpeg
        return Image.open(io.BytesIO(jpeg)).convert("RGBA")
    if tag.code in (20, 36):
        _, fmt, width, height = struct.unpack_from("<HBHH", payload, 0)
        offset = 7
        if fmt == 3:
            count = payload[offset] + 1
            offset += 1
        data = zlib.decompress(payload[offset:])
        if fmt == 3:
            entry = 4 if tag.code == 36 else 3
            palette = data[:count * entry]
            pixels = data[count * entry:]
            stride = (width + 3) & ~3
            out = Image.new("RGBA", (width, height))
            for py in range(height):
                for px in range(width):
                    index = pixels[py * stride + px]
                    if tag.code == 36:
                        a, r, g, b = palette[index * 4:index * 4 + 4]
                    else:
                        r, g, b = palette[index * 3:index * 3 + 3]
                        a = 255
                    out.putpixel((px, py), (r, g, b, a))
            return out
        if fmt == 5:
            out = Image.new("RGBA", (width, height))
            for py in range(height):
                for px in range(width):
                    i = (py * width + px) * 4
                    if tag.code == 36:
                        a, r, g, b = data[i:i + 4]
                        if a and a != 255:
                            r = min(255, r * 255 // a)
                            g = min(255, g * 255 // a)
                            b = min(255, b * 255 // a)
                    else:
                        r, g, b = data[i + 1:i + 4]
                        a = 255
                    out.putpixel((px, py), (r, g, b, a))
            return out
        if fmt == 4:
            stride = (width * 2 + 3) & ~3
            out = Image.new("RGBA", (width, height))
            for py in range(height):
                for px in range(width):
                    value = struct.unpack_from("<H", data, py * stride + px * 2)[0]
                    r = (value >> 10) & 0x1F
                    g = (value >> 5) & 0x1F
                    b = value & 0x1F
                    out.putpixel((px, py), (r * 255 // 31, g * 255 // 31, b * 255 // 31, 255))
            return out
    return None


def parse_document(path: Path) -> Document:
    swf = read_swf(path)
    doc = Document(path, swf.sha256)
    for tag_id, name in swf.symbols():
        doc.names[tag_id] = name
    jpeg_tables_data = b""
    for tag in swf.tags:
        if tag.code == 8:
            jpeg_tables_data = tag.payload
    for tag in swf.tags:
        code = tag.code
        if code in (6, 20, 21, 35, 36):
            bitmap = decode_bitmap(tag, jpeg_tables_data)
            if bitmap is not None:
                doc.bitmaps[int.from_bytes(tag.payload[:2], "little")] = bitmap
        elif code in (2, 22, 32, 83):
            doc.shapes[int.from_bytes(tag.payload[:2], "little")] = read_shape(tag.payload, code)
        elif code in (46, 84):
            doc.morphs.add(int.from_bytes(tag.payload[:2], "little"))
        elif code in (10, 11, 33, 37, 48, 75, 91):
            doc.texts.add(int.from_bytes(tag.payload[:2], "little"))
        elif code == 39:
            sprite_id = int.from_bytes(tag.payload[:2], "little")
            try:
                frames = parse_sprite(tag.payload[4:])
            except Exception as exc:
                doc.errors.append(f"sprite {sprite_id}: {exc}")
                continue
            doc.sprites[sprite_id] = Sprite(frames)
    return doc


def parse_sprite(payload: bytes) -> list[list[DisplayEntry]]:
    from swf import iter_tags
    display: dict[int, DisplayEntry] = {}
    frames: list[list[DisplayEntry]] = []
    tags = 0
    for tag in iter_tags(payload):
        tags += 1
        if tags > MAX_TAGS:
            raise ValueError("tag limit")
        code = tag.code
        if code == 1:
            frames.append([DisplayEntry(**vars(entry)) for entry in display.values()])
            if len(frames) > MAX_FRAMES:
                raise ValueError("frame limit")
        elif code == 26:
            bits = Bits(tag.payload)
            flags = bits.u8()
            depth = bits.u16()
            character = None
            matrix = Matrix()
            color = ColorTransform()
            clip = 0
            name = None
            if flags & 0x02:
                character = bits.u16()
            if flags & 0x04:
                matrix = read_matrix(bits)
            if flags & 0x08:
                color = read_cxform(bits, True)
            if flags & 0x10:
                bits.u16()
            if flags & 0x20:
                name = tag.payload[bits.byte:].split(b"\0")[0].decode("utf-8", "replace")
                bits.byte += len(name) + 1
            if flags & 0x40:
                clip = bits.u16()
            if flags & 0x01:
                existing = display.get(depth)
                if existing is not None:
                    display[depth] = DisplayEntry(
                        depth,
                        character if character is not None else existing.character,
                        matrix if flags & 0x04 else existing.matrix,
                        color if flags & 0x08 else existing.color,
                        existing.ratio,
                        clip if flags & 0x40 else existing.clip_depth,
                        name if flags & 0x20 else existing.name,
                    )
            else:
                display[depth] = DisplayEntry(depth, character, matrix, color, 0, clip, name)
        elif code == 70:
            bits = Bits(tag.payload)
            flags = bits.u8()
            flags2 = bits.u8()
            depth = bits.u16()
            character = None
            matrix = Matrix()
            color = ColorTransform()
            clip = 0
            name = None
            if flags & 0x02:
                character = bits.u16()
            if flags & 0x04:
                matrix = read_matrix(bits)
            if flags & 0x08:
                color = read_cxform(bits, True)
            if flags & 0x10:
                bits.u16()
            if flags & 0x20:
                name = tag.payload[bits.byte:].split(b"\0")[0].decode("utf-8", "replace")
                bits.byte += len(name) + 1
            if flags & 0x40:
                clip = bits.u16()
            if flags & 0x01:
                existing = display.get(depth)
                if existing is not None:
                    display[depth] = DisplayEntry(
                        depth,
                        character if character is not None else existing.character,
                        matrix if flags & 0x04 else existing.matrix,
                        color if flags & 0x08 else existing.color,
                        existing.ratio,
                        clip if flags & 0x40 else existing.clip_depth,
                        name if flags & 0x20 else existing.name,
                    )
            else:
                display[depth] = DisplayEntry(depth, character, matrix, color, 0, clip, name)
        elif code == 4:
            bits = Bits(tag.payload)
            character = bits.u16()
            depth = bits.u16()
            matrix = read_matrix(bits)
            if bits.byte < len(tag.payload):
                color = read_cxform(bits, True)
            else:
                color = ColorTransform()
            display[depth] = DisplayEntry(depth, character, matrix, color)
        elif code == 28:
            depth = struct.unpack_from("<H", tag.payload, 0)[0]
            display.pop(depth, None)
        elif code == 5:
            depth = struct.unpack_from("<H", tag.payload, 0)[0]
            display.pop(depth, None)
        elif code == 0:
            break
    if not frames:
        frames.append([DisplayEntry(**vars(entry)) for entry in display.values()])
    return frames


def apply_color(image: Image.Image, color: ColorTransform) -> Image.Image:
    if color.is_identity():
        return image
    r, g, b, a = image.split()
    if color.mult_r != 1 or color.add_r:
        r = r.point(lambda value: max(0, min(255, int(value * color.mult_r + color.add_r))))
    if color.mult_g != 1 or color.add_g:
        g = g.point(lambda value: max(0, min(255, int(value * color.mult_g + color.add_g))))
    if color.mult_b != 1 or color.add_b:
        b = b.point(lambda value: max(0, min(255, int(value * color.mult_b + color.add_b))))
    if color.mult_a != 1 or color.add_a:
        a = a.point(lambda value: max(0, min(255, int(value * color.mult_a + color.add_a))))
    return Image.merge("RGBA", (r, g, b, a))


@dataclass
class Rendered:
    image: Image.Image
    origin_x: float
    origin_y: float


class Renderer:
    def __init__(self, document: Document):
        self.document = document
        self.cache: dict[tuple[int, int, int], Rendered | None] = {}

    def render(self, character: int, frame: int = 0, depth: int = 0) -> Rendered | None:
        if depth > MAX_DEPTH:
            return None
        key = (character, frame, depth)
        if key in self.cache:
            return self.cache[key]
        doc = self.document
        result = None
        if character in doc.bitmaps:
            image = doc.bitmaps[character]
            result = Rendered(image, 0.0, 0.0)
        elif character in doc.shapes:
            result = self.render_shape(doc.shapes[character])
        elif character in doc.sprites:
            sprite = doc.sprites[character]
            index = max(0, min(frame, len(sprite.frames) - 1))
            result = self.render_frame(sprite.frames[index], depth + 1)
        self.cache[key] = result
        return result

    def render_shape(self, shape: Shape) -> Rendered:
        left, top, right, bottom = shape.bounds
        width = max(1, int(math.ceil(right - left)))
        height = max(1, int(math.ceil(bottom - top)))
        if width * height > MAX_PIXELS:
            raise ValueError("shape too large")
        canvas = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        for fill_index, style in shape.fills.items():
            contours = [path.points for path in shape.paths if path.fill == fill_index]
            if not contours:
                continue
            mask = Image.new("L", (width, height), 0)
            for points in contours:
                local = [(x - left, y - top) for x, y in points]
                layer = Image.new("L", (width, height), 0)
                ImageDraw.Draw(layer).polygon(local, fill=255)
                mask = ImageChops.difference(mask, layer)
            if style.kind == "solid" and style.color:
                layer = Image.new("RGBA", (width, height), style.color)
                layer.putalpha(ImageChops.multiply(layer.getchannel("A"), mask))
                canvas.alpha_composite(layer)
            elif style.kind == "gradient" and style.gradient:
                layer = self.render_gradient(style, width, height, left, top)
                layer.putalpha(ImageChops.multiply(layer.getchannel("A"), mask))
                canvas.alpha_composite(layer)
            elif style.kind == "bitmap" and style.bitmap_id in self.document.bitmaps and style.matrix:
                layer = self.render_bitmap_fill(style, width, height, left, top)
                layer.putalpha(ImageChops.multiply(layer.getchannel("A"), mask))
                canvas.alpha_composite(layer)
        for line in shape.line_paths:
            style = shape.lines.get(line.style)
            if style is None:
                continue
            local = [(x - left, y - top) for x, y in line.points]
            ImageDraw.Draw(canvas).line(local, fill=style.color, width=max(1, int(round(style.width))), joint="curve")
        return Rendered(canvas, left, top)

    def render_bitmap_fill(self, style: FillStyle, width: int, height: int, left: float, top: float) -> Image.Image:
        source = self.document.bitmaps[style.bitmap_id].convert("RGBA")
        inverse = style.matrix.inverse()
        if style.repeat and width * height <= 262144:
            out = Image.new("RGBA", (width, height))
            target = out.load()
            origin = source.load()
            for oy in range(height):
                for ox in range(width):
                    bx = int(inverse.a * (ox + left) + inverse.b * (oy + top) + inverse.tx) % source.width
                    by = int(inverse.c * (ox + left) + inverse.d * (oy + top) + inverse.ty) % source.height
                    target[ox, oy] = origin[bx, by]
            return out
        tx = inverse.a * left + inverse.b * top + inverse.tx
        ty = inverse.c * left + inverse.d * top + inverse.ty
        return source.transform(
            (width, height),
            Image.AFFINE,
            (inverse.a, inverse.b, tx, inverse.c, inverse.d, ty),
            resample=Image.NEAREST,
        )

    def render_gradient(self, style: FillStyle, width: int, height: int, left: float, top: float) -> Image.Image:
        image = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        records = style.gradient or []
        if not records:
            return image
        if width * height > 65536:
            return Image.new("RGBA", (width, height), (128, 128, 128, 255))
        inverse = style.matrix.inverse() if style.matrix else Matrix()
        pixels = image.load()
        for py in range(height):
            for px in range(width):
                gx, gy = inverse.apply(px + left, py + top)
                t = max(0.0, min(1.0, (gx + 1.0) / 2.0))
                color = sample_gradient(records, t)
                pixels[px, py] = color
        return image

    def render_frame(self, entries: list[DisplayEntry], depth: int) -> Rendered | None:
        drawables = []
        masks = []
        for entry in entries:
            if entry.character is None:
                continue
            child = self.render(entry.character, 0, depth)
            if child is None:
                continue
            width = child.image.width
            height = child.image.height
            corners = [
                entry.matrix.apply(child.origin_x + dx, child.origin_y + dy)
                for dx, dy in ((0, 0), (width, 0), (0, height), (width, height))
            ]
            left = min(point[0] for point in corners)
            top = min(point[1] for point in corners)
            right = max(point[0] for point in corners)
            bottom = max(point[1] for point in corners)
            transformed = transform_image(child.image, entry.matrix, child.origin_x, child.origin_y, left, top, right, bottom)
            if transformed is None:
                continue
            transformed = apply_color(transformed, entry.color)
            item = (entry, transformed, left, top)
            if entry.clip_depth > entry.depth:
                masks.append(item)
                drawables.append(item)
            else:
                drawables.append(item)
        if not drawables:
            return None
        left = min(item[2] for item in drawables)
        top = min(item[3] for item in drawables)
        right = max(item[2] + item[1].width for item in drawables)
        bottom = max(item[3] + item[1].height for item in drawables)
        canvas = Image.new("RGBA", (max(1, int(math.ceil(right - left))), max(1, int(math.ceil(bottom - top)))), (0, 0, 0, 0))
        for entry, image, x, y in drawables:
            if entry.clip_depth > entry.depth:
                continue
            mask_entry = next((mask for mask in masks if mask[0].depth < entry.depth <= mask[0].clip_depth), None)
            if mask_entry is not None:
                mask_image = mask_entry[1]
                mask_canvas = Image.new("L", image.size, 0)
                mask_canvas.paste(mask_image.getchannel("A"), (int(mask_entry[2] - x), int(mask_entry[3] - y)))
                image = image.copy()
                image.putalpha(ImageChops.multiply(image.getchannel("A"), mask_canvas))
            canvas.alpha_composite(image, (int(x - left), int(y - top)))
        return Rendered(canvas, left, top)


def transform_image(image: Image.Image, matrix: Matrix, origin_x: float, origin_y: float, left: float, top: float, right: float, bottom: float) -> Image.Image | None:
    width = max(1, int(math.ceil(right - left)))
    height = max(1, int(math.ceil(bottom - top)))
    if width * height > MAX_PIXELS:
        return None
    full = matrix.multiply(Matrix(1, 0, 0, 1, origin_x, origin_y))
    inverse = full.inverse()
    shift_tx = inverse.a * left + inverse.b * top + inverse.tx
    shift_ty = inverse.c * left + inverse.d * top + inverse.ty
    coeffs = (inverse.a, inverse.b, shift_tx, inverse.c, inverse.d, shift_ty)
    return image.transform((width, height), Image.AFFINE, coeffs, resample=Image.BICUBIC)


def sample_gradient(records: list[tuple[int, tuple[int, int, int, int]]], t: float) -> tuple[int, int, int, int]:
    position = t * 255.0
    previous = records[0]
    for record in records:
        if position <= record[0]:
            if record[0] == previous[0]:
                return record[1]
            f = (position - previous[0]) / (record[0] - previous[0])
            return tuple(int(previous[1][i] + (record[1][i] - previous[1][i]) * f) for i in range(4))
        previous = record
    return records[-1][1]
