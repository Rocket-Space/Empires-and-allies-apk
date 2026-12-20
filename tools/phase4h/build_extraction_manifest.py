#!/usr/bin/env python3
import argparse
import hashlib
import json
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

IDENTITY = {
    "586c2e8bb0c04ffbe9ffa00c94396075": {"name": "Units_Sea.swf", "evidence": "indice hash:ruta 28396/28513"},
    "d8353e1698de6696f9f4baa6a08c2fd9": {"name": "Seasons_April.swf", "evidence": "STRUCTURAL_MATCH de Fase 4G"},
    "416f66daae6dffda502ece1e186e9682": {"name": "Miniseries011_Main.swf", "evidence": "paquete Miniseries011_Main_fla, no verificado con indice"},
}


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def png_info(path):
    data = path.read_bytes()
    if not data.startswith(b"\x89PNG"):
        return None
    width, height = struct.unpack_from(">II", data, 16)
    color_type = data[25]
    alpha = color_type in (4, 6) or (color_type == 3 and b"tRNS" in data)
    return {"width": width, "height": height, "alpha": alpha}


def main():
    parser = argparse.ArgumentParser(description="Manifiesto de extraccion de Fase 4H")
    parser.add_argument("--source", default="recovery/phase4g/extracted/manifest.json")
    parser.add_argument("--phase4h-manifest", default="recovery/phase4h/recovery_manifest.json")
    parser.add_argument("--output", default="recovery/phase4h/extracted/manifest.json")
    parser.add_argument("--report", default="recovery/phase4h/extracted/EXTRACTION_REPORT.md")
    args = parser.parse_args()

    source = json.loads((ROOT / args.source).read_text(encoding="utf-8"))
    recovered = json.loads((ROOT / args.phase4h_manifest).read_text(encoding="utf-8"))
    entries = []
    for item in source["entries"]:
        digest = item["source"].rsplit("/", 1)[-1].replace(".swf", "")
        identity = IDENTITY.get(digest, {"name": "desconocida", "evidence": "sin evidencia"})
        images = []
        for image in item["images"]:
            for name in image.get("files", []):
                path = ROOT / "recovery/phase4g/extracted" / Path(item["source"]).stem / "images" / name
                images.append({
                    "symbol": image["symbol"],
                    "symbol_id": image.get("tag_id"),
                    "format": image.get("kind"),
                    "width": image.get("width"),
                    "height": image.get("height"),
                    "alpha": name.endswith(".alpha.png") or image.get("kind") == "jpeg3",
                    "file": path.relative_to(ROOT).as_posix(),
                    "sha256": sha256(path),
                    "size": path.stat().st_size,
                })
        entries.append({
            "library": identity["name"],
            "identity_evidence": identity["evidence"],
            "swf": item["source"],
            "swf_sha256": item["sha256"],
            "swf_size": item["size"],
            "symbols": item["symbols"],
            "abc_classes": len(item["abc_classes"]),
            "sprites": len(item["sprites"]),
            "sounds": len(item["sounds"]),
            "fonts": len(item["fonts"]),
            "dependencies": item["library_references"],
            "images": images,
        })
    standalone = []
    for entry in recovered["entries"]:
        if entry.get("status") != "recovered" or entry.get("stored") is False:
            continue
        path = ROOT / "recovery/phase4h/recovered" / entry["file"]
        info = png_info(path) or {}
        standalone.append({
            "file": entry["file"],
            "sha256": sha256(path),
            "md5": hashlib.md5(path.read_bytes()).hexdigest(),
            "format": "png",
            "width": info.get("width"),
            "height": info.get("height"),
            "alpha": info.get("alpha"),
            "source_url": entry.get("original_url"),
        })
    output = {
        "library_entries": len(entries),
        "extracted_image_files": sum(len(entry["images"]) for entry in entries),
        "standalone_recovered_png": len(standalone),
        "entries": entries,
        "standalone": standalone,
    }
    (ROOT / args.output).write_text(json.dumps(output, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")

    lines = [
        "# Fase 4H - Extraccion",
        "",
        "No se han recuperado bibliotecas SWF nuevas: las 69 del repositorio KNDJK/EAA son duplicados exactos de archivos locales y se registraron sin almacenarse dos veces.",
        "La extraccion de las 3 bibliotecas del CDN ya existe en `recovery/phase4g/extracted/`; este manifiesto la referencia con hashes y metadatos, sin duplicar los bytes.",
        "",
        "| Biblioteca | SWF SHA-256 (12) | Simbolos | Imagenes | Sprites | Sonidos | Fuentes |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for entry in entries:
        lines.append(f"| {entry['library']} | `{entry['swf_sha256'][:12]}` | {entry['symbols']} | {len(entry['images'])} | {entry['sprites']} | {entry['sounds']} | {entry['fonts']} |")
    lines.extend([
        "",
        f"PNG sueltos recuperados y verificados por MD5: {len(standalone)}.",
        "",
        "Cada imagen del manifiesto incluye biblioteca de origen, SHA-256 del SWF, id de simbolo, nombre logico, formato, dimensiones, alpha, dependencias y SHA-256 del archivo extraido.",
    ])
    (ROOT / args.report).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({"libraries": len(entries), "images": output["extracted_image_files"], "standalone": len(standalone)}))


if __name__ == "__main__":
    main()
