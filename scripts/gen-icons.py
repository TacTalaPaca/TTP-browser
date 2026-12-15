#!/usr/bin/env python3
# Render the Varanis logo SVGs into the PNG sizes used by the build.
# Usage: gen-icons.py ROOT
import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageFilter

SIZES = (16, 32, 48, 64, 128, 192, 256, 384, 512)
LOGO_SIZES = (192, 384)


def render(tool, svg, size, out):
    subprocess.run(
        [tool, "-w", str(size), "-h", str(size), "-o", str(out), str(svg)],
        check=True,
    )


def render_desktop(tool, white_svg, size, out):
    # White artwork on transparency, with a dark outline so it stays
    # readable on light and dark panels. No background disc.
    tmp = out.with_name(f".tmp-icon{size}.png")
    render(tool, white_svg, size, tmp)
    art = Image.open(tmp).convert("RGBA")
    outline_size = 3 if size < 256 else 5
    mask = art.getchannel("A").filter(ImageFilter.MaxFilter(outline_size))
    under = Image.new("RGBA", art.size, (0, 0, 0, 0))
    under.putalpha(mask)
    black = Image.new("RGBA", art.size, (0, 0, 0, 255))
    under = Image.composite(black, under, mask)
    result = Image.alpha_composite(under, art)
    result.save(out)
    tmp.unlink(missing_ok=True)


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
        render_desktop(tool, dark, size, out / f"icon{size}.png")
    scalable = dark.read_text(encoding="utf-8")
    scalable = scalable.replace(
        'width="1874" height="1875"', 'width="512" height="512"', 1
    )
    # Match the 512px PNG outline: 2px outside the artwork at 512. The
    # stroke sits under the white fill so the artwork keeps its size.
    stroke = 2 * 2 * 1874 / 512
    scalable = scalable.replace(
        'fill="#FFFFFF"',
        f'fill="#FFFFFF" stroke="#000000" stroke-width="{stroke:.2f}" '
        'stroke-linejoin="round" paint-order="stroke fill"',
        1,
    )
    if 'stroke="#000000"' not in scalable:
        raise SystemExit("icons: scalable logo has no fill path")
    (out / "varanis.svg").write_text(scalable, encoding="utf-8")
    for size in LOGO_SIZES:
        render(tool, light, size, out / f"logo{size}.png")
        render(tool, dark, size, out / f"logo-dark{size}.png")
    print("icons: rendered window icons and in-app logos")


if __name__ == "__main__":
    main()
