#!/usr/bin/env python3
import sys
from pathlib import Path

from PIL import Image


def main():
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("android-native/app/src/main/assets/recursos/icon_flag.png")
    image = Image.open(path).convert("RGBA")
    pixels = image.load()
    for y in range(image.height):
        for x in range(image.width):
            r, g, b, a = pixels[x, y]
            if y < 44 or y > 89 or max(r, g, b) < 24:
                pixels[x, y] = (r, g, b, 0)
    image.save(path)
    print(path)


if __name__ == "__main__":
    main()
