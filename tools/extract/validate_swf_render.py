from __future__ import annotations

import argparse
import json
from pathlib import Path

from PIL import Image, ImageChops

from swf_render import Document, Renderer, parse_document

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_SWF = ROOT / "assets" / "ZGame.109338.swf"
DEFAULT_OUT = ROOT / "build" / "swf-render" / "validation"


def alpha_bbox(image: Image.Image) -> tuple[int, int, int, int] | None:
    return image.getchannel("A").getbbox()


def compare(ours: Image.Image, reference: Image.Image) -> dict:
    ours_box = alpha_bbox(ours)
    ref_box = alpha_bbox(reference)
    if ours_box is None or ref_box is None:
        return {"comparable": False, "reason": "empty alpha"}
    ours = ours.crop(ours_box)
    reference = reference.crop(ref_box)
    width = max(ours.width, reference.width)
    height = max(ours.height, reference.height)
    canvas_ours = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    canvas_ref = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    canvas_ours.alpha_composite(ours, (0, 0))
    canvas_ref.alpha_composite(reference, (0, 0))
    diff = ImageChops.difference(canvas_ours.convert("RGB"), canvas_ref.convert("RGB"))
    pixels = list(diff.getdata())
    mean = sum(sum(pixel) for pixel in pixels) / (len(pixels) * 3)
    alpha_ours = canvas_ours.getchannel("A")
    alpha_ref = canvas_ref.getchannel("A")
    inter = ImageChops.multiply(alpha_ours, alpha_ref)
    union = ImageChops.lighter(alpha_ours, alpha_ref)
    intersection = sum(inter.getdata()) / 255.0
    union_pixels = sum(union.getdata()) / 255.0
    return {
        "comparable": True,
        "ours_size": list(ours.size),
        "reference_size": list(reference.size),
        "mean_rgb_difference": round(mean, 3),
        "alpha_iou": round(intersection / union_pixels, 4) if union_pixels else 0.0,
    }


def sprite_frames(directory: Path, tag_id: int) -> list[Path]:
    for candidate in sorted((directory / "sprites").glob("DefineSprite_*")):
        rest = candidate.name[len("DefineSprite_"):]
        digits = rest.split("_")[0]
        if digits.isdigit() and int(digits) == tag_id:
            return sorted(candidate.glob("*.png"))
    return []


def find_reference(directory: Path, tag_id: int, kind: str) -> Path | None:
    if not directory.exists():
        return None
    if kind == "shape":
        direct = directory / "shapes" / f"{tag_id}.png"
        if direct.exists():
            return direct
        return None
    if kind == "sprite":
        frames = sprite_frames(directory, tag_id)
        if frames:
            return frames[0]
    return None


def leaf_kinds(document: Document, character: int, depth: int = 0) -> set[str]:
    if depth > 6:
        return {"deep"}
    if character in document.bitmaps:
        return {"bitmap"}
    if character in document.shapes:
        return {"shape"}
    if character in document.texts:
        return {"text"}
    if character in document.morphs:
        return {"morph"}
    sprite = document.sprites.get(character)
    if sprite is None:
        return {"other"}
    result: set[str] = set()
    for entry in sprite.frames[0]:
        if entry.character is not None:
            result |= leaf_kinds(document, entry.character, depth + 1)
    return result


def kinds(document: Document, frame) -> list[str]:
    result = []
    for entry in frame:
        if entry.character in document.bitmaps:
            result.append("bitmap")
        elif entry.character in document.shapes:
            result.append("shape")
        elif entry.character in document.sprites:
            result.append("sprite")
        elif entry.character in document.texts:
            result.append("text")
        elif entry.character in document.morphs:
            result.append("morph")
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--swf", default=str(DEFAULT_SWF))
    parser.add_argument("--out", default=str(DEFAULT_OUT))
    parser.add_argument("--ffdec", default=None)
    args = parser.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    ffdec = Path(args.ffdec) if args.ffdec else None
    document = parse_document(Path(args.swf))
    renderer = Renderer(document)
    report: dict = {
        "swf": str(Path(args.swf).relative_to(ROOT)) if Path(args.swf).is_relative_to(ROOT) else args.swf,
        "sha256": document.sha256,
        "counts": {
            "bitmaps": len(document.bitmaps),
            "shapes": len(document.shapes),
            "sprites": len(document.sprites),
            "morphs": len(document.morphs),
            "texts": len(document.texts),
        },
        "cases": {},
    }

    bitmap_id = next(iter(document.bitmaps))
    bitmap = renderer.render(bitmap_id)
    if bitmap:
        path = out / f"bitmap_{bitmap_id}.png"
        bitmap.image.save(path)
        report["cases"]["bitmap"] = {"id": bitmap_id, "size": list(bitmap.image.size), "file": path.name}

    multi = None
    for sid, sprite in document.sprites.items():
        frame_kinds = kinds(document, sprite.frames[0])
        leaves = set()
        for entry in sprite.frames[0]:
            if entry.character is not None:
                leaves |= leaf_kinds(document, entry.character)
        solid = all(
            all(style.kind == "solid" for style in document.shapes[entry.character].fills.values())
            for entry in sprite.frames[0]
            if entry.character in document.shapes
        )
        if len(frame_kinds) >= 2 and leaves <= {"shape"} and solid:
            candidate = renderer.render(sid, 0)
            if candidate and alpha_bbox(candidate.image):
                multi = (sid, sprite, candidate)
                break
    if multi:
        sid, sprite, rendered = multi
        if True:
            path = out / f"sprite_{sid}.png"
            rendered.image.save(path)
            report["cases"]["nested_sprite"] = {
                "id": sid,
                "frames": len(sprite.frames),
                "children": len(sprite.frames[0]),
                "kinds": kinds(document, sprite.frames[0]),
                "size": list(rendered.image.size),
                "origin": [rendered.origin_x, rendered.origin_y],
                "file": path.name,
            }
            if ffdec:
                reference = find_reference(ffdec, sid, "sprite")
                if reference:
                    report["cases"]["nested_sprite"]["reference"] = reference.name
                    report["cases"]["nested_sprite"]["comparison"] = compare(rendered.image, Image.open(reference).convert("RGBA"))

    shape_id = next(
        (
            sid for sid, shape in document.shapes.items()
            if any(path.fill in shape.fills and shape.fills[path.fill].kind == "solid" for path in shape.paths)
        ),
        None,
    )
    if shape_id is not None:
        rendered = renderer.render(shape_id)
        if rendered:
            path = out / f"shape_{shape_id}.png"
            rendered.image.save(path)
            case = {
                "id": shape_id,
                "paths": len(document.shapes[shape_id].paths),
                "fills": len(document.shapes[shape_id].fills),
                "fill_kinds": sorted({style.kind for style in document.shapes[shape_id].fills.values()}),
                "size": list(rendered.image.size),
                "file": path.name,
            }
            if ffdec:
                reference = find_reference(ffdec, shape_id, "shape")
                if reference:
                    case["reference"] = reference.name
                    case["comparison"] = compare(rendered.image, Image.open(reference).convert("RGBA"))
            report["cases"]["vector_shape"] = case

    animation = max(document.sprites.items(), key=lambda item: len(item[1].frames))
    sid, sprite = animation
    limit = min(len(sprite.frames), 24)
    frames = []
    for index in range(limit):
        rendered = renderer.render(sid, index)
        if rendered:
            frames.append(rendered.image)
    if frames:
        gif = out / f"animation_{sid}.gif"
        frames[0].save(gif, save_all=True, append_images=frames[1:], duration=100, loop=0)
        sheet = Image.new("RGBA", (max(frame.width for frame in frames), sum(frame.height for frame in frames)), (0, 0, 0, 0))
        offset = 0
        for frame in frames:
            sheet.alpha_composite(frame, (0, offset))
            offset += frame.height
        sheet_path = out / f"animation_{sid}_sheet.png"
        sheet.save(sheet_path)
        report["cases"]["animation"] = {
            "id": sid,
            "frames_rendered": len(frames),
            "frames_total": len(sprite.frames),
            "gif": gif.name,
            "sheet": sheet_path.name,
        }
        if ffdec:
            references = sprite_frames(ffdec, sid)
            comparisons = []
            for index, frame in enumerate(frames[:5]):
                if index < len(references):
                    comparisons.append(compare(frame, Image.open(references[index]).convert("RGBA")))
            report["cases"]["animation"]["comparisons"] = comparisons

    mask = next(((sid, sprite) for sid, sprite in document.sprites.items() if any(e.clip_depth for e in sprite.frames[0])), None)
    if mask:
        sid, sprite = mask
        rendered = renderer.render(sid, 0)
        if rendered:
            path = out / f"mask_{sid}.png"
            rendered.image.save(path)
            report["cases"]["mask"] = {
                "id": sid,
                "clip_depths": sorted({e.clip_depth for e in sprite.frames[0] if e.clip_depth}),
                "size": list(rendered.image.size),
                "file": path.name,
            }
            if ffdec:
                reference = find_reference(ffdec, sid, "sprite")
                if reference:
                    report["cases"]["mask"]["comparison"] = compare(rendered.image, Image.open(reference).convert("RGBA"))

    rotation = None
    for sid, sprite in document.sprites.items():
        for entry in sprite.frames[0]:
            if abs(entry.matrix.b) > 0.01 or abs(entry.matrix.c) > 0.01:
                candidate = renderer.render(sid, 0)
                if candidate and alpha_bbox(candidate.image):
                    rotation = (sid, sprite, entry, candidate)
                    break
        if rotation:
            break
    if rotation:
        sid, _, entry, rendered = rotation
        path = out / f"rotation_{sid}.png"
        rendered.image.save(path)
        report["cases"]["rotation"] = {
            "id": sid,
            "matrix": {"a": entry.matrix.a, "b": entry.matrix.b, "c": entry.matrix.c, "d": entry.matrix.d},
            "size": list(rendered.image.size),
            "file": path.name,
        }

    alpha = None
    for sid, sprite in document.sprites.items():
        for entry in sprite.frames[0]:
            if 0.0 < entry.color.mult_a < 0.99 or entry.color.add_a != 0:
                candidate = renderer.render(sid, 0)
                if candidate and alpha_bbox(candidate.image):
                    alpha = (sid, sprite, entry, candidate)
                    break
        if alpha:
            break
    if alpha:
        sid, _, entry, rendered = alpha
        path = out / f"alpha_{sid}.png"
        rendered.image.save(path)
        report["cases"]["alpha"] = {
            "id": sid,
            "mult_alpha": entry.color.mult_a,
            "add_alpha": entry.color.add_a,
            "size": list(rendered.image.size),
            "file": path.name,
        }

    (out / "report.json").write_text(json.dumps(report, indent=1))
    print(json.dumps(report, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
