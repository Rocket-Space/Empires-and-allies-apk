from __future__ import annotations

import argparse
import resource
import statistics
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RENDER = ROOT / "tools" / "render" / "render_island.py"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--runs", type=int, default=3)
    parser.add_argument("--width", type=int, default=1080)
    parser.add_argument("--height", type=int, default=1920)
    parser.add_argument("--zoom", type=float, default=0.5)
    args = parser.parse_args()
    out = Path("/data/data/com.termux/files/usr/tmp/opencode/bench-island.png")
    times = []
    for _ in range(args.runs):
        start = time.perf_counter()
        subprocess.run(
            [
                sys.executable, str(RENDER),
                "--width", str(args.width), "--height", str(args.height),
                "--zoom", str(args.zoom), "--out", str(out),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
        )
        times.append(time.perf_counter() - start)
    usage = resource.getrusage(resource.RUSAGE_CHILDREN)
    print(
        f"runs={args.runs} mean={statistics.mean(times):.2f}s "
        f"min={min(times):.2f}s max={max(times):.2f}s "
        f"maxrss={usage.ru_maxrss / 1024:.0f}MiB "
        f"viewport={args.width}x{args.height} zoom={args.zoom}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
