#!/usr/bin/env python3
# Patch product brand inside browser/omni.ja.
# Usage: patch-omni-branding.py ROOT BUILD
import base64
import re
from pathlib import Path

from PIL import Image

from omnijar import extract, replace, require_paths  # pyright: ignore[reportImplicitRelativeImport]

ROOT, BUILD = require_paths()
ICONS = ROOT / "build" / "icons"
LOGO_LIGHT = ROOT / "assets" / "icons" / "varanis-logo-circle.png"
LOGO_SMALL = LOGO_LIGHT
OMNI = BUILD / "browser" / "omni.ja"
WORK = BUILD / "omni-work"

BRAND_DIR = Path("chrome/browser/content/branding")

# Vendor stays Mozilla. Vendor strings name the service operator, as in
# crash reporting, telemetry and account services. Product strings are Varanis.
BRAND_FTL = """-brand-shorter-name = Varanis
-brand-short-name = Varanis
-brand-shortcut-name = Varanis
-brand-full-name = Varanis
-brand-product-name = Varanis
-vendor-short-name = Mozilla
trademarkInfo = Varanis is based on Firefox ESR.
"""

BRAND_PROPERTIES = """brandShorterName=Varanis
brandShortName=Varanis
brandFullName=Varanis
vendorShortName=Mozilla
"""

WORDMARK_SVG = """<!-- This Source Code Form is subject to the terms of the Mozilla Public
   - License, v. 2.0. If a copy of the MPL was not distributed with this
   - file, You can obtain one at http://mozilla.org/MPL/2.0/. -->
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 359 80">
  <text x="179.5" y="57" text-anchor="middle" font-family="sans-serif" font-size="52" font-weight="bold" fill="context-fill">Varanis</text>
</svg>
"""


def icon(size):
    return ICONS / f"icon{size}.png"


def logo(size, dark=False):
    name = f"logo-dark{size}.png" if dark else f"logo{size}.png"
    return ICONS / name


def svg_wrap(png, size):
    data = base64.b64encode(png.read_bytes()).decode("ascii")
    with Image.open(png) as image:
        width, height = image.size
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" '
        f'width="{size}" height="{size}" viewBox="0 0 {width} {height}">'
        f'<image width="{width}" height="{height}" '
        f'href="data:image/png;base64,{data}"/>'
        "</svg>\n"
    )


def main():
    for size in (16, 32, 48, 64, 128, 192, 256, 384):
        if not icon(size).exists():
            raise SystemExit(f"omni: missing {icon(size)} (run gen-icons.py)")
    for size in (192, 384):
        if not logo(size).exists() or not logo(size, dark=True).exists():
            raise SystemExit("omni: missing in-app logo renders (run gen-icons.py)")

    extract(OMNI, WORK, "omni")
    if not (WORK / "localization/en-US/branding/brand.ftl").exists():
        raise SystemExit("omni: extract failed")

    (WORK / "localization/en-US/branding/brand.ftl").write_text(BRAND_FTL, encoding="utf-8")
    (WORK / "chrome/en-US/locale/branding/brand.properties").write_text(BRAND_PROPERTIES, encoding="utf-8")

    bdir = WORK / BRAND_DIR
    for size in (16, 32, 48, 64, 128):
        (bdir / f"icon{size}.png").write_bytes(icon(size).read_bytes())
    for name, size, dark in (
        ("about-logo.png", 192, False),
        ("about-logo@2x.png", 384, False),
        ("about-logo-private.png", 192, True),
        ("about-logo-private@2x.png", 384, True),
    ):
        (bdir / name).write_bytes(logo(size, dark).read_bytes())
    logo_svg = svg_wrap(logo(384), 512)
    (bdir / "about-logo.svg").write_text(logo_svg, encoding="utf-8")
    (bdir / "about-logo-accent.svg").write_text(logo_svg, encoding="utf-8")
    favicon = svg_wrap(icon(128), 32)
    (bdir / "favicon.svg").write_text(favicon, encoding="utf-8")
    (bdir / "about-wordmark.svg").write_text(WORDMARK_SVG, encoding="utf-8")
    (bdir / "firefox-wordmark.svg").write_text(WORDMARK_SVG, encoding="utf-8")

    # Every ICO frame is rendered from the SVG at its own size, not resized
    # from one large bitmap.
    ico_sizes = (16, 32, 48, 128, 256)
    ico_frames = {
        size: Image.open(icon(size)).convert("RGBA") for size in ico_sizes
    }
    ico_frames[256].save(
        bdir / "document.ico",
        format="ICO",
        sizes=[(size, size) for size in ico_sizes],
        append_images=[ico_frames[size] for size in ico_sizes[:-1]],
    )

    replace(OMNI, WORK)
    print("omni: brand patched")


if __name__ == "__main__":
    main()
