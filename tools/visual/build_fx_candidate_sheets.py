from __future__ import annotations

import json
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "extract"))
sys.path.insert(0, str(ROOT / "tools" / "visual"))

from build_contact_sheets import PER_PAGE, build_page
from swf_render import Renderer, parse_document

OUT = ROOT / "build" / "visual-catalog" / "fx-candidates"
PREVIEW = ROOT / "docs" / "phase4" / "contact-sheets"


def main() -> int:
    data = json.loads((ROOT / "build" / "visual-catalog" / "fx-cross-search.json").read_text())
    entries = []
    for path, info in data["weapon_fx"].items():
        document = parse_document(ROOT / path)
        renderer = Renderer(document)
        for symbol in info["railgun_symbols"]:
            sprite = document.sprites.get(symbol["id"])
            best = None
            best_score = -1
            best_frame = -1
            if sprite is not None:
                for frame_index in range(min(len(sprite.frames), 120)):
                    rendered = renderer.render(symbol["id"], frame_index)
                    if rendered is None:
                        continue
                    box = rendered.image.getchannel("A").getbbox()
                    score = (box[2] - box[0]) * (box[3] - box[1]) if box else 0
                    if score > best_score:
                        best = rendered.image
                        best_score = score
                        best_frame = frame_index
            entries.append({
                "label": symbol["name"],
                "meta": f"{Path(path).name} #{symbol['id']} frame {best_frame}",
                "sub": symbol["kind"],
                "sprite": best,
                "reason": "sin render",
            })
    OUT.mkdir(parents=True, exist_ok=True)
    PREVIEW.mkdir(parents=True, exist_ok=True)
    pages = []
    for start in range(0, len(entries), PER_PAGE):
        page = build_page(entries[start:start + PER_PAGE])
        path = OUT / f"page-{start // PER_PAGE + 1:03d}.png"
        page.convert("RGB").save(path)
        pages.append(path)
    if pages:
        Image.open(pages[0]).save(PREVIEW / "fx-candidates-page-1.png")
    print(json.dumps({"candidates": len(entries), "pages": len(pages)}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
