#!/bin/sh
# Unpack clean ESR and apply Varanis branding and configs. Linux only.
set -eu
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PRODUCT="$(tr -d ' \r\n\t' < "$ROOT/VERSION")"
ESR="$(tr -d ' \r\n\t' < "$ROOT/ESR_VERSION")"
case "$PRODUCT" in
  ""|.*|*.|*.*.*|*[!0-9.]*)
    echo "customize: bad VERSION: $PRODUCT" >&2; exit 1 ;;
esac
case "$ESR" in
  [0-9]*.[0-9]*.[0-9]*esr) ;;
  *) echo "customize: bad ESR_VERSION: $ESR" >&2; exit 1 ;;
esac
SRC_TAR="$ROOT/sources/firefox-${ESR}.tar.xz"
BUILD="$ROOT/build/firefox"

[ -f "$SRC_TAR" ] || { echo "customize: missing $SRC_TAR (run fetch-esr.sh)"; exit 1; }

echo "customize: unpacking fresh $ESR..."
rm -rf "$BUILD"
mkdir -p "$ROOT/build"
tar -xf "$SRC_TAR" -C "$ROOT/build"

# application.ini rebrand. Keeps Version and BuildID.
INI="$BUILD/application.ini"
sed -i 's/^Vendor=.*/Vendor=Varanis/' "$INI"
sed -i 's/^Name=.*/Name=Varanis/' "$INI"
sed -i 's/^RemotingName=.*/RemotingName=varanis/' "$INI"
grep -E '^(Vendor|Name|RemotingName)=' "$INI"

# compiled identity rebrand. Vendor, remoting name and media service name.
python3 "$ROOT/scripts/patch-appdata.py" "$ROOT" "$BUILD"
python3 "$ROOT/scripts/patch-mpris.py" "$ROOT" "$BUILD"

# distribution identity and policies
sed "s/@PRODUCT@/$PRODUCT/g" "$ROOT/configs/distribution.ini" \
  > "$BUILD/distribution/distribution.ini"
grep -q "@PRODUCT@" "$BUILD/distribution/distribution.ini" \
  && { echo "customize: version placeholder left in distribution.ini"; exit 1; }
cp "$ROOT/configs/policies.json" "$BUILD/distribution/policies.json"
python3 -m json.tool "$BUILD/distribution/policies.json" >/dev/null
echo "policies.json: valid JSON"

# default prefs. Product version and base ESR come from the two version files.
sed "s/@PRODUCT@/$PRODUCT/g; s/@ESR@/$ESR/g" "$ROOT/configs/varanis.js" \
  > "$BUILD/defaults/pref/varanis.js"
grep -q "@PRODUCT@\|@ESR@" "$BUILD/defaults/pref/varanis.js" \
  && { echo "customize: version placeholder left in varanis.js"; exit 1; }
echo "customize: varanis.js version $PRODUCT, base $ESR"

# autoconfig. Grants the bundled uBlock Origin private window access.
cp "$ROOT/configs/autoconfig.js" "$BUILD/defaults/pref/autoconfig.js"
cp "$ROOT/configs/varanis.cfg" "$BUILD/varanis.cfg"

# bundled extensions (installed on first run)
if [ -d "$ROOT/assets" ] && ls "$ROOT"/assets/*.xpi >/dev/null 2>&1; then
  mkdir -p "$BUILD/distribution/extensions"
  cp "$ROOT"/assets/*.xpi "$BUILD/distribution/extensions/"
  echo "customize: bundled extensions -> $(ls "$BUILD/distribution/extensions" | tr '\n' ' ')"
fi

# logo renders. The PNG is the only source.
python3 "$ROOT/scripts/gen-icons.py" "$ROOT"

# product brand inside omni.ja
python3 "$ROOT/scripts/patch-omni-branding.py" "$ROOT" "$BUILD"

# neutral theme inside both omni jars
python3 "$ROOT/scripts/patch-omni-theme.py" "$ROOT" "$BUILD"

# window icons from the same renders
ICON_SRC="$ROOT/build/icons"
ICON_DEST="$BUILD/browser/chrome/icons/default"
mkdir -p "$ICON_DEST"
for size in 16 32 48 64 128; do
  cp "$ICON_SRC/icon${size}.png" "$ICON_DEST/default${size}.png"
done
echo "icons: replaced $(ls "$ICON_DEST"/default*.png | wc -l) window icons"

# launcher and installed product version
cp "$ROOT/assets/varanis-launcher.sh" "$BUILD/varanis"
chmod +x "$BUILD/varanis"
printf '%s\n' "$PRODUCT" > "$BUILD/varanis.version"

echo "customize: done -> $BUILD"
