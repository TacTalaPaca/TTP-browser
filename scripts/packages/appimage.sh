#!/bin/sh
# AppImage from the staged tree, with the pinned appimagetool.
set -eu
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
. "$ROOT/scripts/packages/common.sh"

stage="$1"
tool_dir="$ROOT/build/tools"
tool="$tool_dir/appimagetool-x86_64.AppImage"
tool_url="https://github.com/AppImage/appimagetool/releases/download/1.9.1/appimagetool-x86_64.AppImage"
tool_sum="$ROOT/packaging/appimage/appimagetool.sha256"

mkdir -p "$tool_dir"
verify_tool() {
  (
    cd "$tool_dir"
    sha256sum -c "$tool_sum"
  )
}
if [ ! -f "$tool" ]; then
  echo "appimage: downloading appimagetool 1.9.1"
  curl -fL --retry 3 "$tool_url" -o "$tool"
fi
chmod +x "$tool"
if ! verify_tool; then
  echo "appimage: cached appimagetool failed verification, downloading again"
  rm -f "$tool"
  curl -fL --retry 3 "$tool_url" -o "$tool"
  chmod +x "$tool"
  verify_tool
fi

work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
appdir="$work/Varanis.AppDir"
mkdir -p "$appdir"
cp -a "$stage"/. "$appdir"/
cp "$ROOT/assets/varanis.desktop" "$appdir/varanis.desktop"
cp "$ROOT/build/icons/icon512.png" "$appdir/varanis.png"
cp "$ROOT/assets/icons/varanis-logo.svg" "$appdir/varanis.svg"
cp "$ROOT/packaging/appimage/AppRun" "$appdir/AppRun"
chmod +x "$appdir/AppRun"
ln -sf varanis.png "$appdir/.DirIcon"

out="$OUT/Varanis-${VERSION}-x86_64.AppImage"
rm -f "$out"
if ! ARCH=x86_64 "$tool" --no-appstream "$appdir" "$out"; then
  echo "appimage: retrying with an extracted appimagetool"
  rm -rf "$tool_dir/squashfs-root"
  (
    cd "$tool_dir"
    "$tool" --appimage-extract >/dev/null
  )
  ARCH=x86_64 "$tool_dir/squashfs-root/AppRun" --no-appstream \
    "$appdir" "$out"
  rm -rf "$tool_dir/squashfs-root"
fi
echo "appimage: $(basename "$out")"
