#!/bin/sh
# RPM package. rpmbuild gets a source tar of the staged tree and a spec.
set -eu
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
. "$ROOT/scripts/packages/common.sh"
stage="$1"

top="$(mktemp -d)"
trap 'rm -rf "$top"' EXIT
mkdir -p "$top/BUILD" "$top/RPMS" "$top/SOURCES" "$top/SPECS" "$top/SRPMS"
src="$top/src/varanis-${VERSION}"
mkdir -p "$src"
cp -a "$stage"/. "$src/"
tar -czf "$top/SOURCES/varanis-${VERSION}.tar.gz" \
  -C "$top/src" "varanis-${VERSION}"

{
  sed -e "s/@VERSION@/$VERSION/" \
      -e "s/@REVISION@/$REVISION/" \
      -e "s|@DEPENDS@|$RPM_DEPENDS|" \
      -e "s|@SUMMARY@|$SUMMARY|" \
      -e "s|@LICENSE@|$LICENSE|" \
      -e "s|@HOMEPAGE@|$HOMEPAGE|" \
      -e "s|@VENDOR@|$VENDOR|" \
      -e "s|@MAINTAINER@|$MAINTAINER|" \
      "$ROOT/packaging/rpm/varanis.spec.in"
  printf '\n%%changelog\n* %s %s - %s-%s\n' \
    "$(LC_ALL=C date '+%a %b %d %Y')" "$MAINTAINER" "$VERSION" "$REVISION"
  changelog_bullets | sed 's/^/- /'
} > "$top/SPECS/varanis.spec"

rpmbuild --define "_topdir $top" -bb "$top/SPECS/varanis.spec"
cp "$top"/RPMS/x86_64/varanis-"${VERSION}"-"${REVISION}"*.rpm "$OUT/"
echo "rpm: $(basename "$OUT"/varanis-"${VERSION}"-"${REVISION}"*.rpm)"
