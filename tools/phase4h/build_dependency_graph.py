#!/usr/bin/env python3
import argparse
import collections
import glob
import json
import os
import re
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "extract"))

from swf import parse_name_table, read_swf  # noqa: E402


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
    names = []
    for _ in range(count):
        if offset + 2 > len(payload):
            break
        offset += 2
        name, offset = cstring(payload, offset)
        names.append(name)
    return url, names


def local_swfs():
    found = []
    for base in ("assets", "mods"):
        for dirpath, _, names in os.walk(ROOT / base):
            for name in names:
                if name.lower().endswith(".swf"):
                    found.append(Path(dirpath) / name)
    return sorted(found)


def strongly_connected(nodes, edges):
    adjacency = collections.defaultdict(list)
    for source, target in edges:
        if source in nodes and target in nodes:
            adjacency[source].append(target)
    index = {}
    low = {}
    stack = []
    on_stack = set()
    counter = [0]
    result = []

    def visit(node):
        index[node] = low[node] = counter[0]
        counter[0] += 1
        stack.append(node)
        on_stack.add(node)
        for neighbor in adjacency[node]:
            if neighbor not in index:
                visit(neighbor)
                low[node] = min(low[node], low[neighbor])
            elif neighbor in on_stack:
                low[node] = min(low[node], index[neighbor])
        if low[node] == index[node]:
            component = []
            while True:
                member = stack.pop()
                on_stack.discard(member)
                component.append(member)
                if member == node:
                    break
            if len(component) > 1:
                result.append(sorted(component))

    for node in sorted(nodes):
        if node not in index:
            visit(node)
    return sorted(result)


def main():
    sys.setrecursionlimit(100000)
    parser = argparse.ArgumentParser(description="Grafo de dependencias de bibliotecas externas")
    parser.add_argument("--priorities", default="recovery/phase4h/catalog/library_priorities.json")
    parser.add_argument("--matrix", default="recovery/phase4g/diff/zgame_revision_matrix.json")
    parser.add_argument("--xml", default="recovery/cdn/manifests/*.xml")
    parser.add_argument("--output", default="recovery/phase4h/dependencies/dependency_graph.json")
    parser.add_argument("--mermaid", default="recovery/phase4h/dependencies/dependency_graph.mmd")
    parser.add_argument("--report", default="recovery/phase4h/dependencies/DEPENDENCY_REPORT.md")
    parser.add_argument("--mermaid-limit", type=int, default=40)
    args = parser.parse_args()

    priorities = json.loads((ROOT / args.priorities).read_text(encoding="utf-8"))["libraries"]
    matrix = json.loads((ROOT / args.matrix).read_text(encoding="utf-8"))

    nodes = {}
    edges = []
    for library in priorities:
        nodes[library] = {"id": library, "type": "external_library", "missing": True, "priority": priorities[library]["priority"], "category": priorities[library]["category"]}
    for revision in matrix["revisions"]:
        node = f"ZGame.{revision}"
        nodes[node] = {"id": node, "type": "client", "missing": False}
        for value in matrix["revisions"][revision].get("external_swf", []):
            library = os.path.basename(value)
            if library and library != ".swf":
                edges.append({"from": node, "to": library, "kind": "client_reference", "evidence": value})

    for name in sorted(glob.glob(str(ROOT / args.xml))):
        path = Path(name)
        text = path.read_text(encoding="utf-8", errors="replace")
        libraries = set(re.findall(r'<load asset="(?:assets/[^"]*?/)?([A-Za-z0-9_\-]+\.swf)"', text))
        libraries.update(re.findall(r'asset url="(?:assets/[^"]*?/)?([A-Za-z0-9_\-]+\.swf)/', text))
        node = f"settings:{path.name}"
        nodes[node] = {"id": node, "type": "settings", "missing": False}
        for library in sorted(libraries):
            edges.append({"from": node, "to": library, "kind": "settings_reference", "evidence": path.name})

    exports = collections.defaultdict(set)
    imports = collections.defaultdict(set)
    for path in local_swfs():
        try:
            swf = read_swf(path)
        except Exception:
            continue
        relative = path.relative_to(ROOT).as_posix()
        exported = {name for _, name in swf.symbols()}
        exports[relative] = exported
        nodes.setdefault(relative, {"id": relative, "type": "local_library", "missing": False})
        for tag in swf.tags:
            if tag.code == 57:
                url, names = parse_imports(tag.payload)
                imports[relative].add(os.path.basename(url))
                for name in names:
                    edges.append({"from": relative, "to": os.path.basename(url), "kind": "import_assets", "evidence": name})
    shared = collections.defaultdict(set)
    for path, names in exports.items():
        for name in names:
            if name.startswith(("fl.", "flash.", "mx.")):
                continue
            shared[name].add(path)
    pair_shared = collections.Counter()
    for name, paths in shared.items():
        ordered = sorted(paths)
        for first in range(len(ordered)):
            for second in range(first + 1, len(ordered)):
                pair_shared[(ordered[first], ordered[second])] += 1
    for (first, second), count in sorted(pair_shared.items()):
        smaller = min(len(exports[first]), len(exports[second]))
        if count >= 5 or (smaller and count / smaller >= 0.5):
            edges.append({
                "from": first,
                "to": second,
                "kind": "shared_symbol_inferred",
                "evidence": f"{count} simbolos compartidos",
            })

    for source, targets in imports.items():
        nodes.setdefault(source, {"id": source, "type": "local_library", "missing": False})
        for target in targets:
            nodes.setdefault(target, {"id": target, "type": "library", "missing": False})

    confirmed = {(edge["from"], edge["to"]) for edge in edges if edge["kind"] != "shared_symbol_inferred"}
    cycles = strongly_connected(set(nodes), confirmed)
    roots = sorted(node for node, data in nodes.items() if data["type"] in ("client", "settings"))
    missing_nodes = sorted(node for node, data in nodes.items() if data.get("missing"))
    dependents = collections.Counter(edge["to"] for edge in edges if edge["kind"] in ("client_reference", "settings_reference"))
    output = {
        "nodes": nodes,
        "edges": edges,
        "stats": {
            "nodes": len(nodes),
            "edges": len(edges),
            "confirmed_edges": len(confirmed),
            "inferred_edges": len(edges) - len(confirmed),
            "roots": len(roots),
            "missing_libraries": len(missing_nodes),
            "cycles": cycles,
            "shared_symbols": sum(1 for paths in shared.values() if len(paths) > 1),
        },
        "roots": roots,
        "missing_libraries": missing_nodes,
        "top_missing_by_reference": dependents.most_common(30),
    }
    destination = ROOT / args.output
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(output, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")

    mermaid = ["flowchart LR"]
    shown = [node for node, _ in dependents.most_common(args.mermaid_limit)]
    for revision in sorted(node for node in nodes if node.startswith("ZGame.")):
        mermaid.append(f'  {revision.replace(".", "_")}["{revision}"]')
    for library in shown:
        mermaid.append(f'  {library.replace(".", "_")}["{library}"]')
    for edge in edges:
        if edge["from"] in roots and edge["to"] in shown and edge["kind"] in ("client_reference", "settings_reference"):
            mermaid.append(f'  {edge["from"].replace(".", "_")} --> {edge["to"].replace(".", "_")}')
    (ROOT / args.mermaid).write_text("\n".join(mermaid) + "\n", encoding="utf-8")

    lines = [
        "# Fase 4H - Grafo de dependencias",
        "",
        "Aristas confirmadas: referencias del cliente, referencias de settings e ImportAssets. Aristas inferidas: nombres de simbolo compartidos entre bibliotecas.",
        "",
        "## Totales",
        "",
        "| Metrica | Valor |",
        "| --- | ---: |",
        f"| Nodos | {output['stats']['nodes']} |",
        f"| Aristas | {output['stats']['edges']} |",
        f"| Confirmadas | {output['stats']['confirmed_edges']} |",
        f"| Inferidas | {output['stats']['inferred_edges']} |",
        f"| Raices (cliente/settings) | {output['stats']['roots']} |",
        f"| Bibliotecas ausentes | {output['stats']['missing_libraries']} |",
        f"| Ciclos | {len(cycles)} |",
        f"| Simbolos compartidos | {output['stats']['shared_symbols']} |",
        "",
        "## Bibliotecas ausentes con mas referencias",
        "",
        "| Biblioteca | Referencias del cliente/settings |",
        "| --- | ---: |",
    ]
    for library, count in output["top_missing_by_reference"]:
        lines.append(f"| {library} | {count} |")
    lines.extend([
        "",
        "## Ciclos detectados",
        "",
        "\n".join(f"- {', '.join(cycle)}" for cycle in cycles) if cycles else "Ninguno.",
        "",
        "## Limitaciones",
        "",
        "- No hay contenido de las bibliotecas externas ausentes: sus dependencias internas no se pueden confirmar.",
        "- Las aristas por simbolo compartido son inferidas, no una prueba de dependencia.",
        "- El grafo Mermaid se limita a las bibliotecas mas referenciadas para que sea legible.",
    ])
    (ROOT / args.report).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({key: value for key, value in output["stats"].items() if key not in ("cycles",)}, ensure_ascii=False), "ciclos", len(cycles))


if __name__ == "__main__":
    main()
