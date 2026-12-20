#!/usr/bin/env python3
import argparse
import json
import shutil
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
IMPORTS = [
    ("analysis/ffdec-zgame/sprites/DefineSprite_206_zgame.assets.ui.PlayerStats.PlayerStats_zgame.assets.ui.PlayerStats.PlayerStats/1.png", "PlayerStats.png", "ui", "barra superior de recursos"),
    ("analysis/ffdec-zgame/sprites/DefineSprite_751_zgame.assets.ui.TutorialPopup_zgame.assets.ui.TutorialPopup/1.png", "TutorialPopup.png", "tutorial", "marco de dialogo de Scarlett"),
    ("analysis/ffdec-zgame/sprites/DefineSprite_249_zgame.assets.ui.quest_bar.QuestButtonMC_zgame.assets.ui.quest_bar.QuestButtonMC/1.png", "QuestButtonMC.png", "missions", "estrella del boton de misiones"),
    ("analysis/ffdec-zgame/sprites/DefineSprite_455_zgame.assets.ui.OptionMenu.OptionMenu2_zgame.assets.ui.OptionMenu.OptionMenu2/1.png", "OptionMenu2.png", "ui", "menu de opciones"),
    ("analysis/ffdec-zgame/sprites/DefineSprite_739_zgame.assets.ui.FriendBar.FriendBarMenu_zgame.assets.ui.FriendBar.FriendBarMenu/1.png", "FriendBarMenu.png", "ui", "barra de amigos"),
    ("analysis/ffdec-zgame/sprites/DefineSprite_984_zgame.libs.GS_Store.StoreWindow_zgame.libs.GS_Store.StoreWindow/1.png", "StoreWindow.png", "store", "ventana de tienda"),
    ("analysis/ffdec-zgame/sprites/DefineSprite_1534_zgame.assets.ui.CombatBar.CombatBarMenu_zgame.assets.ui.CombatBar.CombatBarMenu/1.png", "CombatBarMenu.png", "ui", "barra de combate"),
]


def main():
    parser = argparse.ArgumentParser(description="Importa sprites de UI ya exportados por FFDec")
    parser.add_argument("--source-root", default="/storage/emulated/0/Empires and allies")
    parser.add_argument("--manifest", default="android-native/app/src/main/assets/extracted/manifest.json")
    parser.add_argument("--output", default="android-native/app/src/main/assets/extracted")
    parser.add_argument("--report", default="recovery/phase4j/graphics/imported_ui.json")
    args = parser.parse_args()
    source_root = Path(args.source_root)
    entries = json.loads((ROOT / args.manifest).read_text(encoding="utf-8"))
    existing = {entry["symbol"] for entry in entries}
    output = ROOT / args.output
    imported = []
    skipped = []
    for relative, symbol, category, purpose in IMPORTS:
        source = source_root / relative
        if not source.exists():
            skipped.append({"symbol": symbol, "reason": "origen ausente"})
            continue
        if symbol in existing or (output / symbol).exists():
            skipped.append({"symbol": symbol, "reason": "ya existe"})
            continue
        shutil.copyfile(source, output / symbol)
        data = (output / symbol).read_bytes()
        width, height = struct.unpack_from(">II", data, 16)
        entries.append({
            "swf": "ZGame.109338.swf",
            "symbol": symbol,
            "source": "ffdec-export",
            "tag_id": None,
            "status": "extracted",
            "kind": "png",
            "width": width,
            "height": height,
            "files": [symbol],
            "provenance": f"4J UI importada: {category}: {purpose}",
        })
        existing.add(symbol)
        imported.append({"symbol": symbol, "category": category, "purpose": purpose, "width": width, "height": height})
    (ROOT / args.manifest).write_text(json.dumps(entries, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    report = {"imported": imported, "skipped": skipped, "manifest_entries": len(entries)}
    (ROOT / args.report).parent.mkdir(parents=True, exist_ok=True)
    (ROOT / args.report).write_text(json.dumps(report, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"imported": len(imported), "skipped": len(skipped), "total": len(entries)}))


if __name__ == "__main__":
    main()
