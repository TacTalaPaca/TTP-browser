#!/usr/bin/env python3
# Render the Varanis logo SVGs into the PNG sizes used by the build.
# Usage: gen-icons.py ROOT
import shutil
import subprocess
import sys
from pathlib import Path

SIZES = (16, 32, 48, 64, 128, 192, 256, 384, 512)
LOGO_SIZES = (192, 384)


def render(tool, svg, size, out):
    subprocess.run(
        [tool, "-w", str(size), "-h", str(size), "-o", str(out), str(svg)],
        check=True,
    )


def main():
    if len(sys.argv) < 2:
        raise SystemExit(f"Usage: {Path(sys.argv[0]).name} ROOT")
    root = Path(sys.argv[1])
    icons = root / "assets" / "icons"
    full = icons / "varanis-logo.svg"
    light = icons / "varanis-logo-inverted-nobg.svg"
    dark = icons / "varanis-logo-nobg.svg"
    out = root / "build" / "icons"

    for svg in (full, light, dark):
        if not svg.exists():
            raise SystemExit(f"icons: missing {svg}")
    tool = shutil.which("rsvg-convert")
    if not tool:
        raise SystemExit("icons: rsvg-convert is required (librsvg)")

    out.mkdir(parents=True, exist_ok=True)
    for size in SIZES:
        render(tool, full, size, out / f"icon{size}.png")
    for size in LOGO_SIZES:
        render(tool, light, size, out / f"logo{size}.png")
        render(tool, dark, size, out / f"logo-dark{size}.png")
    print("icons: rendered window icons and in-app logos")


if __name__ == "__main__":
    main()
