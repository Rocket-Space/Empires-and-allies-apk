#!/usr/bin/env python3
import argparse
import collections
import hashlib
import json
import os
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "extract"))

from swf import read_swf  # noqa: E402

FORMATS = {0: "PCM_BE", 1: "ADPCM", 2: "MP3", 3: "PCM_LE", 4: "NELLYMOSER_16", 5: "NELLYMOSER_8", 6: "SPEEX", 11: "AAC"}
RATES = {0: 5512, 1: 11025, 2: 22050, 3: 44100}
CATEGORIES = [
    ("main_music", ("main_theme", "mainmusic", "theme", "anthem", "logo", "title")),
    ("music", ("music", "soundtrack", "song")),
    ("combat", ("battle", "combat", "fight", "attack", "explosion", "impact", "weapon", "cannon", "missile", "railgun")),
    ("ui", ("click", "button", "ui", "popup", "dialog", "select", "hover")),
    ("building", ("build", "construct", "upgrade", "place")),
    ("production", ("produce", "harvest", "collect", "coin", "resource", "farm", "mine", "derrick")),
    ("unit", ("unit", "soldier", "tank", "ship", "plane", "infantry")),
    ("ambient", ("ambient", "ambience", "wind", "waves", "jungle")),
    ("voice", ("voice", "speech", "dialog_vo", "narration")),
]


def classify(name, duration):
    lowered = name.lower()
    for category, tokens in CATEGORIES:
        if any(token in lowered for token in tokens):
            return category
    if duration >= 60:
        return "music"
    return "other"


def main():
    parser = argparse.ArgumentParser(description="Auditoria de los sonidos originales")
    parser.add_argument("--output", default="recovery/phase4i/audio/audio_inventory.json")
    parser.add_argument("--report", default="recovery/phase4i/audio/AUDIO_REPORT.md")
    parser.add_argument("--extract", default="recovery/phase4i/audio/candidates")
    args = parser.parse_args()

    entries = []
    for base in ("assets", "mods"):
        for dirpath, _, names in os.walk(ROOT / base):
            for name in names:
                if not name.lower().endswith(".swf"):
                    continue
                path = Path(dirpath) / name
                try:
                    swf = read_swf(path)
                except Exception:
                    continue
                symbol_names = {tag_id: symbol for tag_id, symbol in swf.symbols()}
                for tag in swf.tags:
                    if tag.code != 14 or len(tag.payload) < 7:
                        continue
                    sound_id = struct.unpack_from("<H", tag.payload, 0)[0]
                    flags = tag.payload[2]
                    sample_count = struct.unpack_from("<I", tag.payload, 3)[0]
                    sound_format = (flags >> 4) & 0x0F
                    rate_code = (flags >> 2) & 0x03
                    size = (flags >> 1) & 0x01
                    channels = 1 if flags & 0x01 else 0
                    rate = RATES[rate_code]
                    duration = sample_count / rate if rate else 0.0
                    data = tag.payload[7:]
                    symbol = symbol_names.get(sound_id, "")
                    entries.append({
                        "swf": path.relative_to(ROOT).as_posix(),
                        "sound_id": sound_id,
                        "symbol": symbol,
                        "format": FORMATS.get(sound_format, f"UNKNOWN_{sound_format}"),
                        "format_code": sound_format,
                        "rate_hz": rate,
                        "bits": 16 if size else 8,
                        "channels": 2 if channels else 1,
                        "samples": sample_count,
                        "duration_s": round(duration, 3),
                        "data_bytes": len(data),
                        "data_sha256": hashlib.sha256(data).hexdigest(),
                        "category": classify(symbol, duration),
                    })
    by_format = collections.Counter(entry["format"] for entry in entries)
    by_category = collections.Counter(entry["category"] for entry in entries)
    longest = sorted(entries, key=lambda entry: entry["duration_s"], reverse=True)[:30]
    music_candidates = [entry for entry in entries if entry["category"] in ("main_music", "music")]
    output = {
        "total": len(entries),
        "by_format": dict(by_format),
        "by_category": dict(by_category),
        "main_music_candidates": music_candidates,
        "longest": longest,
        "entries": entries,
    }
    (ROOT / args.output).parent.mkdir(parents=True, exist_ok=True)
    (ROOT / args.output).write_text(json.dumps(output, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")

    lines = [
        "# Fase 4I - Auditoria de audio",
        "",
        f"Sonidos `DefineSound` inventariados: {len(entries)}.",
        "",
        "## Formatos",
        "",
        "| Formato | Sonidos |",
        "| --- | ---: |",
    ]
    for name, count in by_format.most_common():
        lines.append(f"| {name} | {count} |")
    lines.extend(["", "## Categorias por nombre y duracion", "", "| Categoria | Sonidos |", "| --- | ---: |"])
    for name, count in by_category.most_common():
        lines.append(f"| {name} | {count} |")
    lines.extend(["", "## Sonidos mas largos", "", "| Duracion | Simbolo | SWF | Formato |", "| ---: | --- | --- | --- |"])
    for entry in longest[:15]:
        lines.append(f"| {entry['duration_s']} s | {entry['symbol'] or '(sin nombre)'} | {entry['swf']} | {entry['format']} |")
    lines.extend([
        "",
        "## Musica principal",
        "",
        f"Candidatos por nombre o categoria de musica: {len(music_candidates)}.",
    ])
    if music_candidates:
        lines.append("")
        lines.append("Se listan como candidatos, no como musica principal confirmada; falta comprobacion auditiva.")
    else:
        lines.append("")
        lines.append("MÚSICA PRINCIPAL ORIGINAL NO ENCONTRADA. SE NECESITA EL ARCHIVO DEL USUARIO.")
    (ROOT / args.report).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({"total": len(entries), "formats": dict(by_format), "categories": dict(by_category), "music_candidates": len(music_candidates)}))


if __name__ == "__main__":
    main()
