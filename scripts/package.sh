#!/bin/sh
# Build package formats into dist/, or only the named subset.
set -eu
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
. "$ROOT/scripts/packages/common.sh"

formats="$*"
if [ -z "$formats" ]; then
  formats="tarball deb rpm arch appimage"
fi

require_build
[ -n "$(changelog_bullets)" ] || {
  echo "package: no CHANGELOG entry for $VERSION" >&2
  exit 1
}

if [ "${ALLOW_DIRTY:-0}" != "1" ]; then
  if ! git -C "$ROOT" diff --quiet || ! git -C "$ROOT" diff --cached --quiet; then
    echo "package: commit the current work before a release build" >&2
    echo "package: for a local test build set ALLOW_DIRTY=1" >&2
    exit 1
  fi
fi

old_name=""
old=""
if [ -d "$ROOT/dist" ]; then
  for file in "$ROOT"/dist/varanis_* "$ROOT"/dist/varanis-* "$ROOT"/dist/Varanis-*; do
    [ -e "$file" ] || continue
    base=$(basename "$file")
    case "$base" in
      varanis_*_amd64.deb)
        rest=${base#*_}
        version=${rest%%_*}
        ;;
      varanis-*.rpm|varanis-*.pkg.tar.zst|varanis-*-linux-x86_64.tar.xz|Varanis-*.AppImage)
        rest=${base#*-}
        version=${rest%%-*}
        ;;
      *) continue ;;
    esac
    old_name=varanis
    old=$version
    break
  done
fi
if [ -n "$old" ] && { [ "$old_name" != "varanis" ] || [ "$old" != "$VERSION" ]; }; then
  archive="${TTP_PKGS:-$HOME/TacTalaPaca/TTP-pkgs}/pkgs/$old_name/$old"
  if [ ! -d "$archive" ]; then
    echo "package: previous build $old_name $old is not archived in $archive" >&2
    echo "package: archive it before building $VERSION" >&2
    exit 1
  fi
  echo "package: previous build $old_name $old is archived, clearing dist"
fi

prepare_out

STAGE="$(mktemp -d)"
trap 'rm -rf "$STAGE"' EXIT
stage_root "$STAGE"

for format in $formats; do
  case "$format" in
    tarball) "$ROOT/scripts/packages/tarball.sh" "$STAGE" ;;
    deb) "$ROOT/scripts/packages/deb.sh" "$STAGE" ;;
    rpm) "$ROOT/scripts/packages/rpm.sh" "$STAGE" ;;
    arch) "$ROOT/scripts/packages/arch.sh" "$STAGE" ;;
    appimage) "$ROOT/scripts/packages/appimage.sh" "$STAGE" ;;
    *)
      echo "package: unknown format: $format" >&2
      exit 1
      ;;
  esac
done

write_sums
echo "package: $OUT"
ls -lh "$OUT"
