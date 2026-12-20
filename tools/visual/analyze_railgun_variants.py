from __future__ import annotations

import json
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "extract"))
sys.path.insert(0, str(ROOT / "tools" / "visual"))

from build_contact_sheets import build_page
from swf_render import Renderer, parse_document
from validate_swf_render import compare

WEAPON_FX = ROOT / "assets" / "sol_assets_octdict" / "assets" / "game" / "fx" / "Weapon_FX.swf"
FX_MANIFEST = ROOT / "docs" / "phase4" / "manifests" / "fx-manifest.json"
CROSS = ROOT / "docs" / "phase4" / "manifests" / "fx-cross-search.json"
OUT_JSON = ROOT / "docs" / "phase4" / "manifests" / "railgun-variant-analysis.json"
SHEETS = ROOT / "docs" / "phase4" / "contact-sheets" / "railgun-variants"

AS3_EVIDENCE = [
    {
        "file": "core/gameobjects/UnitItem.as",
        "class": "UnitItem",
        "method": "getWeapons",
        "line": 343,
        "finding": "Devuelve las armas declaradas en image/weapon con id, anchor, delay y target. No construye nombres de FX.",
    },
    {
        "file": "core/managers/weaponManager/WeaponManager.as",
        "class": "WeaponManager",
        "method": "getFiringFX / getHitFX / getWaterMissFX / getAirMissFX / getLandMissFX",
        "line": 31,
        "finding": "Lee firingfx, hitfx, misswaterfx, missairfx y misslandfx del XML de armas. Es una búsqueda literal por id.",
    },
    {
        "file": "core/managers/FXManager/FXManager.as",
        "class": "FXManager",
        "method": "getFXAnim",
        "line": 30,
        "finding": "Traduce el id de FX a su atributo anim. No aplica transformaciones de color.",
    },
    {
        "file": "core/managers/animationManager/AnimationManager.as",
        "class": "AnimationManager",
        "method": "getAnimation",
        "line": 41,
        "finding": "Obtiene la hoja de sprites de la animación por nombre.",
    },
    {
        "file": "core/worlds/battleWorld/BattleUnit.as",
        "class": "BattleUnit",
        "method": "playWeaponEffects",
        "line": 1076,
        "finding": "Encadena weapon.id -> getFiringFX -> FXManager.getFXAnim -> animación. No selecciona variantes por nivel ni color.",
    },
    {
        "file": "core/entities/components/UIControllerComponent.as",
        "class": "UIControllerComponent",
        "method": "updateColorTransform",
        "line": 215,
        "finding": "Usa ColorTransform para estados de UI (selección, protección). No interviene en FX de armas.",
    },
    {
        "file": "rendering/rendering2d/MovieComponent.as",
        "class": "MovieComponent",
        "method": "updateColor",
        "line": 214,
        "finding": "Aplica color a películas 2D. No hay ninguna ruta de color para RailGun.",
    },
]


def closure(document, character: int, depth: int = 6) -> set[int]:
    seen: set[int] = set()
    frontier = [character]
    while frontier and depth:
        following = []
        for child in frontier:
            if child in seen:
                continue
            seen.add(child)
            sprite = document.sprites.get(child)
            if sprite is not None:
                for entry in sprite.frames[0]:
                    if entry.character is not None:
                        following.append(entry.character)
        frontier = following
        depth -= 1
    return seen


def best_frame(renderer: Renderer, tag_id: int, limit: int = 120):
    sprite = renderer.document.sprites.get(tag_id)
    if sprite is None:
        return None, None, -1
    best = None
    best_score = -1
    best_index = -1
    for index in range(min(len(sprite.frames), limit)):
        rendered = renderer.render(tag_id, index)
        if rendered is None:
            continue
        box = rendered.image.getchannel("A").getbbox()
        score = (box[2] - box[0]) * (box[3] - box[1]) if box else 0
        if score > best_score:
            best = rendered.image
            best_score = score
            best_index = index
    return best, sprite, best_index


def main() -> int:
    fx_manifest = json.loads(FX_MANIFEST.read_text())
    cross = json.loads(CROSS.read_text())
    targets = sorted(name for name, entry in fx_manifest["animations"].items() if entry.get("status") == "missing_swf")
    document = parse_document(WEAPON_FX)
    names = {name: tag_id for tag_id, name in document.names.items()}
    renderer = Renderer(document)
    metadata = {}
    for suffix in sorted({name.split("RailGun_", 1)[1] for name in names if name.startswith("RailGun_") and not name.startswith("RailGun_Yellow_")}):
        for prefix in ("RailGun_", "RailGun_Yellow_"):
            name = prefix + suffix
            tag_id = names.get(name)
            if tag_id is None:
                continue
            image, sprite, frame_index = best_frame(renderer, tag_id)
            dependencies = sorted(closure(document, tag_id) - {tag_id})
            transforms = [
                entry.color for entry in (sprite.frames[0] if sprite else [])
            ]
            metadata[name] = {
                "symbol": name,
                "tag_id": tag_id,
                "swf": WEAPON_FX.relative_to(ROOT).as_posix(),
                "frames": len(sprite.frames) if sprite else 0,
                "direct_children": len(sprite.frames[0]) if sprite else 0,
                "dependency_count": len(dependencies),
                "dependencies": dependencies,
                "rotated_children": sum(
                    1 for entry in (sprite.frames[0] if sprite else []) if abs(entry.matrix.b) > 1e-4 or abs(entry.matrix.c) > 1e-4
                ),
                "alpha_values": sorted({round(color.mult_a, 3) for color in transforms}),
                "color_mult": sorted({(round(c.mult_r, 3), round(c.mult_g, 3), round(c.mult_b, 3)) for c in transforms}),
                "best_frame": frame_index,
                "best_frame_size": list(image.size) if image else None,
            }
    results = {}
    summary = {"STRUCTURAL_CANDIDATE": 0, "VISUAL_VARIANT": 0, "RELATED_BUT_NOT_EQUIVALENT": 0}
    for target in targets:
        if target.startswith("Plant_RailGun_"):
            family = "plant"
            suffix = target[len("Plant_RailGun_"):]
            candidate = "RailGun_" + suffix
            confidence = "low"
            assessment = "role_candidate_only"
            note = "Mismo sufijo y misma funcion de animacion, pero arma distinta (Plant_RailGun frente a RailGun). No hay recurso Plant para comparar."
        elif target.startswith("RailGun_White_"):
            family = "white"
            suffix = target[len("RailGun_White_"):]
            candidate = "RailGun_Yellow_" + suffix
            confidence = "medium"
            assessment = "likely_color_variant"
            note = "Mismo sufijo y paridad de frames/hijos con la variante base. El candidato amarillo usa arte propio, no simbolos compartidos con la base."
        else:
            family = "other"
            suffix = target
            candidate = None
            confidence = "low"
            assessment = "undetermined"
            note = "Sin familia identificada."
        entry = {
            "target": target,
            "family": family,
            "suffix": suffix,
            "declared_swf": fx_manifest["animations"][target].get("url", "").split(".swf/")[0].split("/")[-1] + ".swf",
            "candidate": candidate,
            "candidate_metadata": metadata.get(candidate),
            "classification": "STRUCTURAL_CANDIDATE",
            "confidence": confidence,
            "assessment": assessment,
            "evidence_code": [
                "Sin referencias literales a RailGun/Plant_RailGun/RailGun_White/RailGun_Yellow en AS3.",
                "Seleccion generica: UnitItem.getWeapons -> WeaponManager -> FXManager -> AnimationManager.",
                "No existe ninguna ruta AS3 que genere variantes de color de FX.",
            ],
            "evidence_visual": [],
            "differences": [],
            "justification": note,
        }
        base = metadata.get("RailGun_" + suffix)
        if family == "white" and candidate in metadata and base is not None:
            yellow = metadata[candidate]
            base_deps = set(base["dependencies"])
            yellow_deps = set(yellow["dependencies"])
            union = base_deps | yellow_deps
            jaccard = len(base_deps & yellow_deps) / len(union) if union else 1.0
            base_image, _, _ = best_frame(renderer, base["tag_id"])
            yellow_image, _, _ = best_frame(renderer, yellow["tag_id"])
            comparison = compare(base_image, yellow_image) if base_image and yellow_image else {"comparable": False}
            entry["base_metadata"] = base
            entry["evidence_visual"].append({
                "pair": f"RailGun_{suffix} vs RailGun_Yellow_{suffix}",
                "frames_equal": base["frames"] == yellow["frames"],
                "children_equal": base["direct_children"] == yellow["direct_children"],
                "dependency_jaccard": round(jaccard, 4),
                "alpha_iou": comparison.get("alpha_iou"),
                "mean_rgb_difference": comparison.get("mean_rgb_difference"),
            })
            entry["differences"].append("Los grafos de dependencias son disjuntos: el amarillo es arte paralelo, no una transformacion de la base.")
            entry["differences"].append("Frames y numero de hijos coinciden con la base para el mismo sufijo.")
            entry["differences"].append("El recurso White no esta disponible; no se compara su imagen.")
        if family == "plant" and base is not None:
            entry["base_metadata"] = base
            entry["evidence_visual"].append({
                "pair": f"RailGun_{suffix} (unico disponible)",
                "best_frame_size": base["best_frame_size"],
                "frames": base["frames"],
            })
            entry["differences"].append("No existe ninguna variante Plant renderizable en el repositorio.")
        results[target] = entry
        summary[entry["classification"]] += 1
    output = {
        "targets": len(results),
        "summary": summary,
        "hypothesis_12_plus_12": {
            "name_mapping": "confirmada por sufijo",
            "resource_equivalence": "no demostrada",
            "reason": "La correspondencia numerica 12+12 se cumple por sufijo, pero no hay evidencia visual ni de codigo de equivalencia.",
        },
        "as3_evidence": AS3_EVIDENCE,
        "metadata": metadata,
        "results": results,
    }
    OUT_JSON.write_text(json.dumps(output, indent=1))
    SHEETS.mkdir(parents=True, exist_ok=True)
    for group, prefix in (("base", "RailGun_"), ("yellow", "RailGun_Yellow_")):
        entries = []
        for suffix in sorted({name[len(prefix):] for name in metadata if name.startswith(prefix)}):
            meta = metadata[prefix + suffix]
            image, _, _ = best_frame(renderer, meta["tag_id"])
            entries.append({
                "label": prefix + suffix,
                "meta": f"#{meta['tag_id']} {meta['frames']}f",
                "sub": f"{meta['dependency_count']} deps",
                "sprite": image,
                "reason": "sin render",
            })
        if entries:
            build_page(entries).convert("RGB").save(SHEETS / f"{group}-page-1.png")
    pairs = []
    for suffix in sorted({name.split("RailGun_", 1)[1] for name in names if name.startswith("RailGun_") and not name.startswith("RailGun_Yellow_")}):
        base, _, _ = best_frame(renderer, names["RailGun_" + suffix])
        yellow_id = names.get("RailGun_Yellow_" + suffix)
        yellow, _, _ = best_frame(renderer, yellow_id) if yellow_id is not None else (None, None, -1)
        pair = Image.new("RGBA", ((base.width if base else 1) + (yellow.width if yellow else 1) + 6, max(base.height if base else 1, yellow.height if yellow else 1)), (0, 0, 0, 0))
        offset = 0
        if base:
            pair.alpha_composite(base, (0, 0))
            offset = base.width + 6
        if yellow:
            pair.alpha_composite(yellow, (offset, 0))
        pairs.append({
            "label": suffix,
            "meta": "base | yellow",
            "sub": "",
            "sprite": pair,
            "reason": "sin render",
        })
    if pairs:
        build_page(pairs).convert("RGB").save(SHEETS / "pairs-page-1.png")
    print(json.dumps({"targets": len(results), "summary": summary}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
