#!/usr/bin/env python3
import argparse
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SWF = ROOT / "assets/ZGame.109338.swf"
OUTPUT = ROOT / "recovery/visual-ai/references/storewindow_sprite_984.png"
SPRITE = "DefineSprite_984_zgame.libs.GS_Store.StoreWindow_zgame.libs.GS_Store.StoreWindow"
CACHED = Path("/data/data/com.termux/files/usr/tmp/opencode/storewindow-export") / SPRITE / "1.png"


def find_ffdec_jar():
    candidates = [
        Path.home() / "downloads/ffdec/ffdec-cli.jar",
        ROOT / "tools/ffdec/ffdec-cli.jar",
    ]
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    raise SystemExit("ffdec-cli.jar not found")


def main():
    parser = argparse.ArgumentParser(description="Render StoreWindow sprite 984 from ZGame SWF")
    parser.add_argument("--source", default=str(CACHED))
    args = parser.parse_args()
    source = Path(args.source)
    if not source.is_file():
        work = Path(tempfile.mkdtemp(prefix="storewindow-"))
        subprocess.run(
            ["java", "-jar", str(find_ffdec_jar()), "-format", "sprite:png", "-export", "sprite", str(work), str(SWF)],
            check=True,
        )
        source = work / SPRITE / "1.png"
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, OUTPUT)
    print(f"{source} -> {OUTPUT}")


if __name__ == "__main__":
    main()
