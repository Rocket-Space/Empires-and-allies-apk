#!/usr/bin/env python3
import argparse
import collections
import hashlib
import json
import lzma
import struct
import sys
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "extract"))
sys.path.insert(0, str(ROOT / "tools" / "phase4g"))
sys.path.insert(0, str(ROOT / "tools" / "phase4f"))

from abc_parser import parse_abc  # noqa: E402
from inspect_swf import header_info  # noqa: E402
from swf import parse_name_table, read_swf  # noqa: E402

PRIORITY = ("railgun", "weapon", " fx", "fx_", "effect", "projectile", "explosion", "impact", "building", "bldg", "unit", "anim")
RESOURCE_TAGS = {
    "DefineSprite": 39,
    "DefineShape": {2, 22, 32, 83},
    "DefineBits": {6, 21, 35},
    "DefineBitsLossless": {20, 36},
    "DefineMorphShape": {46, 84},
    "DefineText": {11, 33, 37},
    "DefineFont": {10, 48, 75, 91},
    "DefineSound": {14},
}


def digest_bytes(data, algorithm="sha256"):
    function = hashlib.sha256 if algorithm == "sha256" else hashlib.md5
    return function(data).hexdigest()


def file_digest(path, algorithm="sha256"):
    function = hashlib.sha256 if algorithm == "sha256" else hashlib.md5
    value = function()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            value.update(chunk)
    return value.hexdigest()


def uncompressed_size(path):
    raw = path.read_bytes()
    if raw[:3] == b"CWS":
        return len(zlib.decompress(raw[8:])) + 8
    if raw[:3] == b"ZWS":
        return len(lzma.decompress(raw[12:], format=lzma.FORMAT_ALONE)) + 12
    return len(raw)


def cstring(payload, offset):
    end = payload.find(b"\0", offset)
    if end < 0:
        return payload[offset:].decode("utf-8", "replace"), len(payload)
    return payload[offset:end].decode("utf-8", "replace"), end + 1


def parse_imports(payload):
    url, offset = cstring(payload, 0)
    if offset + 2 > len(payload):
        return url, []
    count = struct.unpack_from("<H", payload, offset)[0]
    offset += 2
    imports = []
    for _ in range(count):
        if offset + 2 > len(payload):
            break
        tag_id = struct.unpack_from("<H", payload, offset)[0]
        offset += 2
        name, offset = cstring(payload, offset)
        imports.append({"id": tag_id, "name": name})
    return url, imports


def inspect_revision(path, revision):
    swf = read_swf(path)
    info = header_info(path)
    counts = collections.Counter()
    place = collections.Counter()
    remove = collections.Counter()
    frame_labels = []
    import_assets = []
    export_assets = []
    for tag in swf.tags:
        if tag.code == 4:
            place["PlaceObject"] += 1
        elif tag.code == 26:
            place["PlaceObject2"] += 1
        elif tag.code == 70:
            place["PlaceObject3"] += 1
        elif tag.code == 5:
            remove["RemoveObject"] += 1
        elif tag.code == 28:
            remove["RemoveObject2"] += 1
        elif tag.code == 43:
            label, _ = cstring(tag.payload, 0)
            frame_labels.append(label)
        elif tag.code == 56:
            export_assets.extend(name for _, name in parse_name_table(tag.payload))
        elif tag.code == 57:
            url, imports = parse_imports(tag.payload)
            import_assets.append({"url": url, "imports": imports})
        for name, codes in RESOURCE_TAGS.items():
            if tag.code in (codes if isinstance(codes, set) else {codes}):
                counts[name] += 1
    symbols = [name for _, name in swf.symbols()]
    classes = {}
    method_count = 0
    body_count = 0
    strings = set()
    abc_names = []
    for tag in swf.tags:
        if tag.code != 82:
            continue
        abc = parse_abc(tag.payload)
        abc_names.append(abc["name"])
        method_count += abc["method_count"]
        body_count += len(abc["method_bodies"])
        strings.update(abc["strings"])
        for name, data in abc["classes"].items():
            if name in classes:
                classes[name]["methods"].update(data["methods"])
            else:
                classes[name] = {"super": data["super"], "interfaces": data["interfaces"], "methods": dict(data["methods"])}
    external = sorted(value for value in strings if value.lower().endswith(".swf") or ".swf?" in value.lower())
    class_names = sorted(classes)
    return {
        "revision": revision,
        "file": path.relative_to(ROOT).as_posix() if path.is_relative_to(ROOT) else str(path),
        "sha256": file_digest(path),
        "md5": file_digest(path, "md5"),
        "size": path.stat().st_size,
        "uncompressed_size": uncompressed_size(path),
        "header": info,
        "total_tags_top_level": len(swf.tags),
        "total_tags_walked": len(list(swf.walk())),
        "tag_counts": swf.tag_counts(),
        "resource_counts": {
            "symbols": len(symbols),
            "export_assets": len(export_assets),
            "import_libraries": len(import_assets),
            "define_sprite": counts["DefineSprite"],
            "define_shape": counts["DefineShape"],
            "define_bits": counts["DefineBits"],
            "define_bits_lossless": counts["DefineBitsLossless"],
            "define_morph_shape": counts["DefineMorphShape"],
            "define_text": counts["DefineText"],
            "define_font": counts["DefineFont"],
            "define_sound": counts["DefineSound"],
            "place_object": sum(place.values()),
            "remove_object": sum(remove.values()),
            "frame_labels": len(frame_labels),
            "abc_tags": len(abc_names),
            "abc_classes": len(classes),
            "abc_methods": method_count,
            "abc_method_bodies": body_count,
        },
        "place_object": dict(place),
        "remove_object": dict(remove),
        "frame_labels": frame_labels,
        "import_assets": import_assets,
        "export_assets": export_assets,
        "external_swf_count": len(external),
        "external_swf": external,
        "class_set_sha256": digest_bytes("\n".join(class_names).encode()),
        "classes": classes,
    }


def diff_classes(base, revision):
    base_names = set(base["classes"])
    revision_names = set(revision["classes"])
    added = sorted(revision_names - base_names)
    removed = sorted(base_names - revision_names)
    modified = []
    priority = []
    methods_added = methods_removed = methods_modified = 0
    for name in sorted(base_names & revision_names):
        first = base["classes"][name]
        second = revision["classes"][name]
        first_methods = first["methods"]
        second_methods = second["methods"]
        local_added = sorted(set(second_methods) - set(first_methods))
        local_removed = sorted(set(first_methods) - set(second_methods))
        local_modified = sorted(method for method in set(first_methods) & set(second_methods) if first_methods[method] != second_methods[method])
        if local_added or local_removed or local_modified or first["super"] != second["super"]:
            methods_added += len(local_added)
            methods_removed += len(local_removed)
            methods_modified += len(local_modified)
            modified.append([name, int(first["super"] != second["super"]), len(local_added), len(local_removed), len(local_modified)])
            if any(token in name.lower() for token in PRIORITY) or any(
                any(token in method.lower() for token in PRIORITY)
                for method in local_added + local_removed + local_modified
            ):
                priority.append([
                    name,
                    len(local_added),
                    len(local_removed),
                    len(local_modified),
                    local_added[:2],
                    local_removed[:2],
                    local_modified[:2],
                ])
    return {
        "classes_added": added,
        "classes_removed": removed,
        "classes_modified": modified,
        "counts": {
            "classes_added": len(added),
            "classes_removed": len(removed),
            "classes_modified": len(modified),
            "methods_added": methods_added,
            "methods_removed": methods_removed,
            "methods_modified": methods_modified,
            "priority_classes": len(priority),
        },
        "priority_changes": priority,
    }


def main():
    parser = argparse.ArgumentParser(description="Matriz estatica de diferencias entre revisiones ZGame")
    parser.add_argument("--inventory", default="recovery/phase4g/revisions/revision_inventory.json")
    parser.add_argument("--output", default="recovery/phase4g/diff/zgame_revision_matrix.json")
    parser.add_argument("--report", default="recovery/phase4g/diff/ZGAME_DIFFERENCES.md")
    args = parser.parse_args()

    inventory = json.loads(Path(args.inventory).read_text(encoding="utf-8"))
    paths = {entry["revision"]: ROOT / entry["recovered_file"] for entry in inventory["entries"]}
    paths["109338"] = ROOT / "assets/ZGame.109338.swf"
    paths["107829"] = ROOT / "mods/gameRevision_107829_swf/assets/ZGame.109338_tracer2.swf"

    revisions = {}
    for revision, path in paths.items():
        revisions[revision] = inspect_revision(path, revision)

    order = ["29603", "30308", "38706", "61388", "74261", "78038", "78846", "95596", "96081", "96723"]
    matrix = {"base_revisions": ["109338", "107829"], "revisions": {}}
    for revision in order:
        data = revisions[revision]
        matrix["revisions"][revision] = {
            key: value for key, value in data.items() if key != "classes"
        }
        matrix["revisions"][revision]["diff_vs_109338"] = diff_classes(revisions["109338"], data)
        matrix["revisions"][revision]["diff_vs_107829"] = {"counts": diff_classes(revisions["107829"], data)["counts"]}
    for base in ("109338", "107829"):
        data = revisions[base]
        matrix["revisions"][base] = {
            key: value for key, value in data.items() if key != "classes"
        }
    matrix["base_diff_107829_to_109338"] = diff_classes(revisions["107829"], revisions["109338"])

    names = order + ["109338", "107829"]
    pairwise = []
    for index, first_name in enumerate(names):
        for second_name in names[index + 1:]:
            first = revisions[first_name]
            second = revisions[second_name]
            first_classes = first["classes"]
            second_classes = second["classes"]
            shared = set(first_classes) & set(second_classes)
            union = set(first_classes) | set(second_classes)
            methods_shared = methods_identical = methods_changed = 0
            for name in shared:
                first_methods = first_classes[name]["methods"]
                second_methods = second_classes[name]["methods"]
                for method in set(first_methods) & set(second_methods):
                    methods_shared += 1
                    if first_methods[method] == second_methods[method]:
                        methods_identical += 1
                    else:
                        methods_changed += 1
            pairwise.append({
                "a": first_name,
                "b": second_name,
                "classes_shared": len(shared),
                "class_jaccard": round(len(shared) / len(union), 4) if union else 0.0,
                "methods_shared": methods_shared,
                "methods_identical": methods_identical,
                "methods_changed": methods_changed,
            })
    matrix["pairwise"] = pairwise
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    Path(args.output).write_text(json.dumps(matrix, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")

    lines = [
        "# Fase 4G - Diferencias entre revisiones ZGame",
        "",
        "Analisis estatico con `tools/phase4g/build_zgame_matrix.py` y `tools/phase4g/abc_parser.py`.",
        "No se ejecuta ningun SWF. Los metodos se comparan por SHA-256 de su bytecode.",
        "Un metodo marcado como modificado tiene bytecode distinto; no implica necesariamente un cambio semantico, porque las revisiones fueron recompiladas.",
        "",
        "## Identidad y estructura",
        "",
        "| Revision | Fecha | Tamano | Descomprimido | SWF | Tags | Simbolos | Sprites | Shapes | DefineBits | BitsLossless | Clases ABC | Metodos ABC |",
        "| --- | --- | ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
        "| 109338 | base | " + " | ".join(str(revisions["109338"][key]) for key in ("size", "uncompressed_size")) + f" | {revisions['109338']['header']['version']} | {revisions['109338']['total_tags_walked']} | {revisions['109338']['resource_counts']['symbols']} | {revisions['109338']['resource_counts']['define_sprite']} | {revisions['109338']['resource_counts']['define_shape']} | {revisions['109338']['resource_counts']['define_bits']} | {revisions['109338']['resource_counts']['define_bits_lossless']} | {revisions['109338']['resource_counts']['abc_classes']} | {revisions['109338']['resource_counts']['abc_methods']} |",
        "| 107829 | base | " + " | ".join(str(revisions["107829"][key]) for key in ("size", "uncompressed_size")) + f" | {revisions['107829']['header']['version']} | {revisions['107829']['total_tags_walked']} | {revisions['107829']['resource_counts']['symbols']} | {revisions['107829']['resource_counts']['define_sprite']} | {revisions['107829']['resource_counts']['define_shape']} | {revisions['107829']['resource_counts']['define_bits']} | {revisions['107829']['resource_counts']['define_bits_lossless']} | {revisions['107829']['resource_counts']['abc_classes']} | {revisions['107829']['resource_counts']['abc_methods']} |",
    ]
    dates = {entry["revision"]: entry.get("game_revision_date") for entry in inventory["entries"]}
    for revision in order:
        data = revisions[revision]
        counts = data["resource_counts"]
        lines.append(
            f"| {revision} | {dates.get(revision) or 'unknown'} | {data['size']} | {data['uncompressed_size']} | {data['header']['version']} | "
            f"{data['total_tags_walked']} | {counts['symbols']} | {counts['define_sprite']} | {counts['define_shape']} | {counts['define_bits']} | {counts['define_bits_lossless']} | {counts['abc_classes']} | {counts['abc_methods']} |"
        )
    lines.extend(["", "## Diferencias de clases frente a 109338", "",
                  "| Revision | Nuevas | Eliminadas | Modificadas | Metodos nuevos | Metodos eliminados | Metodos modificados | Clases prioritarias |",
                  "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"])
    for revision in order:
        diff = matrix["revisions"][revision]["diff_vs_109338"]["counts"]
        lines.append(f"| {revision} | {diff['classes_added']} | {diff['classes_removed']} | {diff['classes_modified']} | {diff['methods_added']} | {diff['methods_removed']} | {diff['methods_modified']} | {diff['priority_classes']} |")
    lines.extend(["", "## Bibliotecas externas SWF", "",
                  "| Revision | Referencias | Nuevas frente a 109338 | Eliminadas frente a 109338 |",
                  "| --- | ---: | ---: | ---: |"])
    base_external = set(revisions["109338"]["external_swf"])
    for revision in order:
        external = set(revisions[revision]["external_swf"])
        lines.append(f"| {revision} | {len(external)} | {len(external - base_external)} | {len(base_external - external)} |")
    lines.extend(["", "## Similitud entre revisiones", "",
                  "| Revision | Revision mas cercana | Jaccard de clases | Metodos identicos | Metodos cambiados |",
                  "| --- | --- | ---: | ---: | ---: |"])
    for name in names:
        related = [pair for pair in pairwise if name in (pair["a"], pair["b"])]
        best = max(related, key=lambda pair: pair["class_jaccard"])
        other = best["b"] if best["a"] == name else best["a"]
        lines.append(f"| {name} | {other} | {best['class_jaccard']} | {best['methods_identical']} | {best['methods_changed']} |")
    lines.extend(["", "## Hallazgos", ""])
    for revision in order:
        data = matrix["revisions"][revision]
        diff = data["diff_vs_109338"]
        priority = [entry[0] for entry in diff["priority_changes"]][:8]
        lines.append(f"- **{revision}**: {diff['counts']['classes_added']} clases nuevas, {diff['counts']['classes_removed']} eliminadas, {diff['counts']['classes_modified']} modificadas. Prioridad: {', '.join(priority) if priority else 'sin cambios en armas/FX/edificios/unidades/animaciones'}.")
    Path(args.report).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"{args.output}: {len(order)} revisiones")
    for revision in order:
        counts = matrix["revisions"][revision]["diff_vs_109338"]["counts"]
        print(revision, counts)


if __name__ == "__main__":
    main()
