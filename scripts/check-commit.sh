#!/bin/sh
# Pre-commit hygiene. Run before staging a release.
set -eu
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

"$ROOT/scripts/check-persistence.sh"

fail=0

check_ignored() {
  path="$1"
  if ! git check-ignore -q --no-index "$path"; then
    echo "check: not ignored: $path"
    fail=1
  fi
}

check_ignored "build/.probe"
check_ignored "dist/.probe"
check_ignored "sources/.probe"
check_ignored "scripts/__pycache__/probe.pyc"

tracked="$(git ls-files -ci --exclude-standard || true)"
if [ -n "$tracked" ]; then
  echo "check: tracked files match .gitignore:"
  echo "$tracked"
  fail=1
fi

# Version bump and changelog entry against HEAD, when anything is staged.
if ! git diff --cached --quiet; then
  if git rev-parse --verify -q HEAD >/dev/null; then
    head_version="$(git show HEAD:VERSION | tr -d ' \r\n\t')"
    cur_version="$(git show :VERSION 2>/dev/null | tr -d ' \r\n\t' || true)"
    [ -n "$cur_version" ] || cur_version="$(tr -d ' \r\n\t' < VERSION)"
    if [ "$cur_version" = "$head_version" ]; then
      echo "check: VERSION not bumped from $head_version"
      fail=1
    else
      head_major=${head_version%%.*}
      head_minor=${head_version#*.}
      cur_major=${cur_version%%.*}
      cur_minor=${cur_version#*.}
      case "$head_minor$cur_minor" in
        *[!0-9]*)
          echo "check: bad version format: $head_version -> $cur_version"
          fail=1
          ;;
        *)
          if [ "$cur_major" = "$head_major" ]; then
            if [ "$cur_minor" -ne $((head_minor + 1)) ]; then
              echo "check: VERSION must go from $head_version to ${head_major}.$((head_minor + 1))"
              fail=1
            fi
          elif [ "$cur_minor" -ne 0 ]; then
            echo "check: major version change must reset the minor to 0: $cur_version"
            fail=1
          fi
          ;;
      esac
    fi
    if ! git show :CHANGELOG.md 2>/dev/null | grep -Fq "## $cur_version"; then
      if ! grep -Fq "## $cur_version" CHANGELOG.md; then
        echo "check: CHANGELOG.md has no entry for $cur_version"
        fail=1
      fi
    fi
  fi
fi

staged_list="$(mktemp)"
trap 'rm -f "$staged_list"' EXIT
git diff --cached --name-only > "$staged_list"
limit=10485760
while IFS= read -r file; do
  [ -n "$file" ] || continue
  if git check-ignore -q --no-index "$file"; then
    echo "check: staged ignored file: $file"
    fail=1
  fi
  case "$file" in
    assets/icons/*|assets/*.xpi) continue ;;
  esac
  [ -f "$file" ] || continue
  size="$(git cat-file -s ":$file" 2>/dev/null || wc -c < "$file")"
  if [ "$size" -gt "$limit" ]; then
    echo "check: large staged file: $file ($size bytes)"
    fail=1
  fi
done < "$staged_list"

if ! git diff --cached --check; then
  fail=1
fi

echo "check: ignored paths"
git status --ignored --short | sed -n 's/^!! //p' | head -20

if [ "$fail" -ne 0 ]; then
  echo "check: FAILED"
  exit 1
fi
echo "check: OK"
