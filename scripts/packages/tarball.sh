#!/bin/sh
# Portable tarball. Contains the app tree, desktop file, 512px PNG and SVG icon.
set -eu
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
. "$ROOT/scripts/packages/common.sh"

tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
cp -a "$BUILD" "$tmp/varanis"
cp "$ROOT/assets/varanis.desktop" "$tmp/varanis/varanis.desktop"
cp "$ROOT/README.md" "$ROOT/LICENSE" "$ROOT/CHANGELOG.md" \
  "$ROOT/packaging/common/copyright" \
  "$ROOT/packaging/common/org.varanis.Varanis.metainfo.xml" \
  "$tmp/varanis/"
mkdir -p "$tmp/varanis/icons"
cp "$ROOT/build/icons/icon512.png" "$tmp/varanis/icons/varanis.png"
cp "$ROOT/assets/icons/varanis-logo.svg" "$tmp/varanis/icons/varanis.svg"
tar -cJf "$OUT/varanis-${VERSION}-linux-x86_64.tar.xz" -C "$tmp" varanis
echo "tarball: varanis-${VERSION}-linux-x86_64.tar.xz"
