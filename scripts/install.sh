#!/bin/sh
# Install a packaged tarball into PREFIX, default ~/.local.
set -eu
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
VER="$(tr -d ' \n' < "$ROOT/VERSION")"
TAR="${1:-$ROOT/dist/varanis-${VER}-linux-x86_64.tar.xz}"
PREFIX="${PREFIX:-$HOME/.local}"
case "$PREFIX" in
  ""|"/"|"$HOME") echo "install: refusing PREFIX=$PREFIX" >&2; exit 1 ;;
esac

[ -f "$TAR" ] || { echo "install: missing $TAR (run package.sh)"; exit 1; }

mkdir -p "$PREFIX/lib" "$PREFIX/bin" "$PREFIX/share/applications" \
  "$PREFIX/share/metainfo" \
  "$PREFIX/share/icons/hicolor/512x512/apps" \
  "$PREFIX/share/icons/hicolor/scalable/apps"
rm -rf "$PREFIX/lib/varanis"
tar -xf "$TAR" -C "$PREFIX/lib"
ln -sf ../lib/varanis/varanis "$PREFIX/bin/varanis"
exec_esc="$(printf '%s' "$PREFIX/bin/varanis" | sed \
  -e 's/\\/\\\\/g' \
  -e 's/"/\\"/g' \
  -e 's/`/\\`/g' \
  -e 's/\$/\\$/g')"
{
  while IFS= read -r line || [ -n "$line" ]; do
    case "$line" in
      Exec=*) printf 'Exec="%s" %%u\n' "$exec_esc" ;;
      *) printf '%s\n' "$line" ;;
    esac
  done < "$PREFIX/lib/varanis/varanis.desktop"
} > "$PREFIX/share/applications/varanis.desktop"
for size in 16 32 48 64 128 256; do
  mkdir -p "$PREFIX/share/icons/hicolor/${size}x${size}/apps"
  cp "$PREFIX/lib/varanis/icons/icon${size}.png" \
    "$PREFIX/share/icons/hicolor/${size}x${size}/apps/varanis.png"
done
cp "$PREFIX/lib/varanis/icons/varanis.png" "$PREFIX/share/icons/hicolor/512x512/apps/varanis.png"
cp "$PREFIX/lib/varanis/icons/varanis.svg" "$PREFIX/share/icons/hicolor/scalable/apps/varanis.svg"
cp "$PREFIX/lib/varanis/org.varanis.Varanis.metainfo.xml" \
  "$PREFIX/share/metainfo/org.varanis.Varanis.metainfo.xml"
command -v update-desktop-database >/dev/null && update-desktop-database "$PREFIX/share/applications" || true
command -v gtk-update-icon-cache >/dev/null && gtk-update-icon-cache -f -t "$PREFIX/share/icons/hicolor" || true
if command -v kbuildsycoca6 >/dev/null 2>&1; then
  kbuildsycoca6 --noincremental >/dev/null 2>&1 || true
elif command -v kbuildsycoca5 >/dev/null 2>&1; then
  kbuildsycoca5 --noincremental >/dev/null 2>&1 || true
fi
echo "install: Varanis installed. Run: varanis"
