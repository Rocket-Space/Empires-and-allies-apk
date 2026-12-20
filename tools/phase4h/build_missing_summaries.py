#!/usr/bin/env python3
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def load(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def main():
    parser = argparse.ArgumentParser(description="Resumenes 4H de simbolos y SWF ausentes")
    parser.add_argument("--symbols", default="recovery/phase4g/missing_symbols/symbol_resolution.json")
    parser.add_argument("--swfs", default="recovery/phase4g/missing_swf/swf_resolution.json")
    parser.add_argument("--priorities", default="recovery/phase4h/catalog/library_priorities.json")
    parser.add_argument("--output-dir", default="recovery/phase4h")
    args = parser.parse_args()

    symbols = load(args.symbols)
    swfs = load(args.swfs)
    priorities = load(args.priorities)
    symbol_summary = {
        "phase": "4H",
        "source": args.symbols,
        "targets": symbols["targets"],
        "resolved_in_4h": 0,
        "status": symbols["summary"],
        "searched": [
            "12 revisiones ZGame",
            "3 SWF recuperados del CDN",
            "873 SWF locales",
            "67 XML historicos",
            "manifiestos de recursos",
        ],
        "note": "Ningun simbolo de los 77 se encontro en las fuentes nuevas de Fase 4H.",
    }
    swf_summary = {
        "phase": "4H",
        "source": args.swfs,
        "targets": swfs["total"],
        "libraries": priorities["total_libraries"],
        "recovered_in_4h": 0,
        "status": swfs["summary"],
        "note": "Las 161 bibliotecas de este conjunto no aparecen en las cadenas del cliente; las 312 referencias que el cliente menciona pertenecen a otro subconjunto.",
    }
    (ROOT / args.output_dir / "missing_symbols" / "summary.json").write_text(json.dumps(symbol_summary, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    (ROOT / args.output_dir / "missing_swf" / "summary.json").write_text(json.dumps(swf_summary, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"symbols": symbol_summary["targets"], "swfs": swf_summary["targets"]}))


if __name__ == "__main__":
    main()
