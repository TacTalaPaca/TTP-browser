#!/usr/bin/env python3
# Render the Varanis logo PNG source into the sizes used by the build.
# Usage: gen-icons.py ROOT
import base64
import sys
from pathlib import Path

from PIL import Image


SIZES = (16, 32, 48, 64, 128, 192, 256, 384, 512)
LOGO_SIZES = (192, 384)
RESAMPLE = Image.Resampling.LANCZOS


def main():
    if len(sys.argv) < 2:
        raise SystemExit(f"Usage: {Path(sys.argv[0]).name} ROOT")
    root = Path(sys.argv[1])
    icons = root / "assets" / "icons"
    source = icons / "varanis-logo-circle.png"
    out = root / "build" / "icons"

    if not source.exists():
        raise SystemExit(f"icons: missing {source}")
    image = Image.open(source).convert("RGBA")
    out.mkdir(parents=True, exist_ok=True)

    for size in SIZES:
        image.resize((size, size), RESAMPLE).save(out / f"icon{size}.png")

    width, height = image.size
    data = base64.b64encode(source.read_bytes()).decode("ascii")
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" '
        f'width="512" height="512" viewBox="0 0 {width} {height}">'
        f'<image width="{width}" height="{height}" '
        f'href="data:image/png;base64,{data}"/>'
        "</svg>\n"
    )
    (out / "varanis.svg").write_text(svg, encoding="utf-8")
    for size in LOGO_SIZES:
        image.resize((size, size), RESAMPLE).save(out / f"logo{size}.png")
        image.resize((size, size), RESAMPLE).save(out / f"logo-dark{size}.png")
    print("icons: rendered window icons and in-app logos")


if __name__ == "__main__":
    main()
