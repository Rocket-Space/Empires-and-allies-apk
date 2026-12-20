from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "visual"))

from audit_original_revisions import PRINTABLE, SWF_REF, _decompress


def raw_strings(revision: dict) -> set[str]:
    path = Path(revision["file"])
    if path.exists():
        body = _decompress(path.read_bytes())
        return {match.decode("ascii", "replace") for match in PRINTABLE.findall(body)}
    raw = revision.get("raw", {})
    return set(raw.get("swf_refs", [])) | set(raw.get("asset_refs", [])) | set(raw.get("railgun", [])) | set(raw.get("weapon_related", []))


def kind_map(revision: dict) -> dict[str, str]:
    return {entry["name"]: entry["kind"] for entry in revision["symbols"]}


def best_identifier(symbol: str, names: set[str]) -> str | None:
    lower = {name.lower(): name for name in names}
    if symbol.lower() in lower:
        return lower[symbol.lower()]
    stem = symbol.split(".")[0].split(":")[0]
    for name in names:
        if name.split(".")[0].split(":")[0] == stem:
            return name
    return None


def classify(symbol: str, swf: str, rev109: dict, rev107: dict, strings109: set[str], strings107: set[str], kinds109: dict, kinds107: dict) -> dict:
    names109 = set(kinds109)
    names107 = set(kinds107)
    in109 = symbol in names109
    in107 = symbol in names107
    swf_name = Path(swf).name
    lib109 = swf_name in rev109.get("raw", {}).get("swf_refs", []) or any(swf_name in text for text in strings109)
    lib107 = swf_name in rev107.get("raw", {}).get("swf_refs", []) or any(swf_name in text for text in strings107)
    string109 = symbol in strings109
    string107 = symbol in strings107
    candidate109 = None if in109 else best_identifier(symbol, names109)
    candidate107 = None if in107 else best_identifier(symbol, names107)
    if in109 or in107:
        primary = "EMBEDDED_IN_CLIENT"
    elif lib109 or lib107:
        primary = "EXTERNAL_LIBRARY_REFERENCED"
    elif string109 or string107:
        primary = "AS3_REFERENCE_ONLY"
    elif candidate109 or candidate107:
        primary = "OTHER_IDENTIFIER_CANDIDATE"
    else:
        primary = "NOT_FOUND"
    return {
        "in_109338": in109,
        "in_107829": in107,
        "tag_kind_109338": kinds109.get(symbol),
        "tag_kind_107829": kinds107.get(symbol),
        "inside_define_sprite": kinds109.get(symbol) == "sprite" or kinds107.get(symbol) == "sprite",
        "library_in_109338": lib109,
        "library_in_107829": lib107,
        "as3_string_in_109338": string109,
        "as3_string_in_107829": string107,
        "other_identifier_109338": candidate109,
        "other_identifier_107829": candidate107,
        "primary": primary,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--revision-109338", default=str(ROOT / "docs" / "phase4" / "manifests" / "revision-109338.json"))
    parser.add_argument("--revision-107829", default=str(ROOT / "docs" / "phase4" / "manifests" / "revision-107829.json"))
    parser.add_argument("--out", default=str(ROOT / "docs" / "phase4" / "manifests" / "missing-resource-reconciliation.json"))
    args = parser.parse_args()
    rev109 = json.loads(Path(args.revision_109338).read_text())
    rev107 = json.loads(Path(args.revision_107829).read_text())
    strings109 = raw_strings(rev109)
    strings107 = raw_strings(rev107)
    kinds109 = kind_map(rev109)
    kinds107 = kind_map(rev107)
    collected: dict[tuple[str, str], dict] = {}

    def add(swf: str, symbol: str, source: str, item: str | None = None) -> None:
        key = (swf, symbol)
        entry = collected.setdefault(key, {"swf": swf, "symbol": symbol, "sources": [], "items": []})
        if source not in entry["sources"]:
            entry["sources"].append(source)
        if item and item not in entry["items"] and len(entry["items"]) < 8:
            entry["items"].append(item)

    catalog_path = ROOT / "build" / "visual-catalog" / "catalog.json"
    if catalog_path.exists():
        catalog = json.loads(catalog_path.read_text())
        for item in catalog["items"]:
            for ref in item["references"]:
                if ref["status"] not in ("present", "alias"):
                    add(ref["swf"], ref["symbol"], f"visual:{ref['status']}", item["name"])
    phase1_path = ROOT / "build" / "generated" / "catalog.json"
    if phase1_path.exists():
        catalog = json.loads(phase1_path.read_text())
        for ref in catalog["references"]:
            if ref["status"] not in ("present", "present_stem"):
                add(Path(ref["swf"]).name, ref["symbol"], f"phase1:{ref['status']}")
    fx_path = ROOT / "docs" / "phase4" / "manifests" / "fx-manifest.json"
    if fx_path.exists():
        fx = json.loads(fx_path.read_text())
        for name, entry in fx["animations"].items():
            if entry.get("status") == "missing_swf" and entry.get("url"):
                swf = entry["url"].split(".swf/")[0].split("/")[-1] + ".swf"
                add(swf, name, "fx:missing_swf", name)
    references = []
    for (swf, symbol), entry in sorted(collected.items()):
        result = classify(symbol, swf, rev109, rev107, strings109, strings107, kinds109, kinds107)
        references.append({**entry, **result})
    by_primary = Counter(ref["primary"] for ref in references)
    railgun = [ref for ref in references if "railgun" in ref["symbol"].lower()]
    libraries = defaultdict(lambda: {"references": 0, "in_109338": False, "in_107829": False})
    for ref in references:
        entry = libraries[Path(ref["swf"]).name]
        entry["references"] += 1
        entry["in_109338"] = entry["in_109338"] or ref["library_in_109338"]
        entry["in_107829"] = entry["in_107829"] or ref["library_in_107829"]
    output = {
        "sources": {
            "109338": {"file": rev109["file"], "sha256": rev109["sha256"]},
            "107829": {"file": rev107["file"], "sha256": rev107["sha256"]},
        },
        "totals": {
            "unique_references": len(references),
            "by_primary": dict(sorted(by_primary.items())),
            "libraries": len(libraries),
            "libraries_referenced_by_client": sum(1 for value in libraries.values() if value["in_109338"] or value["in_107829"]),
            "railgun_references": len(railgun),
        },
        "railgun": railgun,
        "libraries": dict(sorted(libraries.items())),
        "references": references,
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(output, indent=1))
    print(json.dumps(output["totals"], indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
