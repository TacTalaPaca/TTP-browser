#!/bin/sh
# Install a packaged tarball into PREFIX, default ~/.local.
set -eu
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
VER="$(tr -d ' \n' < "$ROOT/VERSION")"
TAR="${1:-$ROOT/dist/varanis-${VER}-linux-x86_64.tar.xz}"
PREFIX="${PREFIX:-$HOME/.local}"

[ -f "$TAR" ] || { echo "install: missing $TAR (run package.sh)"; exit 1; }

mkdir -p "$PREFIX/lib" "$PREFIX/bin" "$PREFIX/share/applications" \
  "$PREFIX/share/icons/hicolor/512x512/apps" \
  "$PREFIX/share/icons/hicolor/scalable/apps"
rm -rf "$PREFIX/lib/varanis"
tar -xf "$TAR" -C "$PREFIX/lib"
ln -sf "$PREFIX/lib/varanis/varanis" "$PREFIX/bin/varanis"
cp "$PREFIX/lib/varanis/varanis.desktop" "$PREFIX/share/applications/varanis.desktop"
sed -i "s|^Exec=.*|Exec=$PREFIX/bin/varanis %u|" "$PREFIX/share/applications/varanis.desktop"
cp "$PREFIX/lib/varanis/icons/varanis.png" "$PREFIX/share/icons/hicolor/512x512/apps/varanis.png"
cp "$PREFIX/lib/varanis/icons/varanis.svg" "$PREFIX/share/icons/hicolor/scalable/apps/varanis.svg"
command -v update-desktop-database >/dev/null && update-desktop-database "$PREFIX/share/applications" || true
command -v gtk-update-icon-cache >/dev/null && gtk-update-icon-cache -f -t "$PREFIX/share/icons/hicolor" || true
echo "install: Varanis installed. Run: varanis"
