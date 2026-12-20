#!/usr/bin/env python3
import argparse
import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
STYLE = """
body { font-family: sans-serif; margin: 2rem; background: #1b1b1b; color: #eee; }
h1, h2 { color: #fff; }
.grid { display: flex; flex-wrap: wrap; gap: 1rem; }
figure { margin: 0; padding: .6rem; background: #2a2a2a; border-radius: .4rem; width: 240px; }
figure img { max-width: 100%; max-height: 180px; display: block; margin: 0 auto; background: repeating-conic-gradient(#444 0 25%, #333 0 50%) 0 0/16px 16px; }
figcaption { font-size: .75rem; margin-top: .4rem; word-break: break-word; }
table { border-collapse: collapse; margin: 1rem 0; }
td, th { border: 1px solid #555; padding: .3rem .5rem; font-size: .8rem; text-align: left; }
a { color: #8cf; }
"""


def page(title, body):
    return f"""<!doctype html>
<html lang="es"><head><meta charset="utf-8"><title>{html.escape(title)}</title><style>{STYLE}</style></head>
<body><p><a href="index.html">Indice</a></p><h1>{html.escape(title)}</h1>{body}</body></html>
"""


def figure(src, caption):
    return f'<figure><img src="{html.escape(src)}" alt="{html.escape(caption)}"><figcaption>{html.escape(caption)}</figcaption></figure>'


def main():
    parser = argparse.ArgumentParser(description="Genera galerias HTML de inspeccion")
    parser.add_argument("--extracted", default="recovery/phase4h/extracted/manifest.json")
    parser.add_argument("--source", default="recovery/phase4g/extracted/manifest.json")
    parser.add_argument("--catalog", default="recovery/phase4h/catalog/library_catalog.json")
    parser.add_argument("--output", default="recovery/phase4h/galleries")
    parser.add_argument("--standalone-prefix", default="../recovered/images")
    args = parser.parse_args()

    extracted = json.loads((ROOT / args.extracted).read_text(encoding="utf-8"))
    source = json.loads((ROOT / args.source).read_text(encoding="utf-8"))
    catalog = json.loads((ROOT / args.catalog).read_text(encoding="utf-8"))
    source_sprites = {item["source"]: item["sprites"] for item in source["entries"]}
    groups = {"units": [], "weapons": [], "ui": [], "other": []}
    sprites = []
    for entry in extracted["entries"]:
        for image in entry["images"]:
            if image["file"].endswith(".alpha.png"):
                continue
            caption = f"{entry['library']} / {image['symbol']} ({image.get('width')}x{image.get('height')}, alpha={image['alpha']})"
            source = Path(image["file"]).relative_to(Path("recovery/phase4g/extracted"))
            target = groups["units"] if entry["library"].startswith(("Units_", "Seasons_")) else groups["ui"]
            target.append(figure("../../phase4g/extracted/" + source.as_posix(), caption))
        for sprite in source_sprites.get(entry["swf"], []):
            sprites.append((entry["library"], sprite))
    for item in extracted["standalone"]:
        logical = catalog["entries"].get(item["md5"], {}).get("logical_paths", [])
        text = " ".join(logical).lower()
        caption = f"{', '.join(logical) or item['file']} ({item['width']}x{item['height']}, alpha={item['alpha']})"
        target = groups["weapons"] if any(token in text for token in ("weapon", "railgun", "turret", "missile", "torpedo", "cannon", "impact")) else groups["other"]
        target.append(figure(args.standalone_prefix + "/" + item["file"], caption))

    output = ROOT / args.output
    output.mkdir(parents=True, exist_ok=True)
    pages = {
        "units": ("Unidades", groups["units"]),
        "weapons": ("Armas y FX", groups["weapons"]),
        "ui": ("UI y pantallas", groups["ui"]),
        "other": ("Otros recursos", groups["other"]),
    }
    for name, (title, items) in pages.items():
        body = '<div class="grid">' + "".join(items) + "</div>" if items else "<p>Sin imagenes en esta categoria.</p>"
        (output / f"{name}.html").write_text(page(title, body), encoding="utf-8")
    sprite_rows = "".join(
        f"<tr><td>{html.escape(library)}</td><td>{sprite['id']}</td><td>{sprite['frames']}</td><td>{html.escape(', '.join(sprite['children'][:8]))}</td></tr>"
        for library, sprite in sprites
    )
    ui_body = (output / "ui.html").read_text(encoding="utf-8")
    ui_body = ui_body.replace("</body>", f"<h2>Sprites (sin renderizar)</h2><table><tr><th>Biblioteca</th><th>ID</th><th>Fotogramas</th><th>Hijos</th></tr>{sprite_rows}</table></body>")
    (output / "ui.html").write_text(ui_body, encoding="utf-8")
    index = "<ul>" + "".join(f'<li><a href="{name}.html">{title}</a> ({len(items)})</li>' for name, (title, items) in pages.items()) + "</ul>"
    index += "<p>Las galerias muestran archivos originales sin modificar. No se generan fotogramas faltantes.</p>"
    (output / "index.html").write_text(page("Galerias Fase 4H", index), encoding="utf-8")
    print({name: len(items) for name, (_, items) in pages.items()}, "sprites", len(sprites))


if __name__ == "__main__":
    main()
