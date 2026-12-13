#!/bin/sh
# Download and verify the ESR tarball listed in ESR_VERSION. Linux x86_64 en-US.
set -eu
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
VER="$(tr -d ' \r\n\t' < "$ROOT/ESR_VERSION")"
case "$VER" in
  [0-9]*.[0-9]*.[0-9]*esr) ;;
  *) echo "fetch: bad ESR_VERSION: $VER" >&2; exit 1 ;;
esac
URL="https://archive.mozilla.org/pub/firefox/releases/${VER}/linux-x86_64/en-US/firefox-${VER}.tar.xz"
OUT="$ROOT/sources/firefox-${VER}.tar.xz"

mkdir -p "$ROOT/sources"
if [ -f "$OUT" ]; then
  echo "fetch: already have $(basename "$OUT")"
else
  echo "fetch: $URL"
  curl -fL --retry 3 -o "$OUT" "$URL"
fi

echo "fetch: verifying against archive SHA256SUMS..."
SUMS="$(mktemp)"
trap 'rm -f "$SUMS" "$SUMS.one"' EXIT
curl -fL --retry 3 -s -o "$SUMS" "https://archive.mozilla.org/pub/firefox/releases/${VER}/SHA256SUMS"
grep -F "linux-x86_64/en-US/firefox-${VER}.tar.xz" "$SUMS" | sed "s|linux-x86_64/en-US/||" > "$SUMS.one" || {
  echo "fetch: ENTRY NOT FOUND in SHA256SUMS"; exit 1
}
(cd "$ROOT/sources" && sha256sum -c "$SUMS.one")
echo "fetch: OK"
