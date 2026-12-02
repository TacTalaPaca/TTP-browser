#!/bin/sh
# Varanis launcher. Uses a separate profile from Firefox.
DIR="$(dirname "$(readlink -f "$0")")"
export MOZ_APP_LAUNCHER="$DIR/varanis"

# ESR requires the profile path to exist. Create it when given.
NEED_PATH=0
HAS_PROFILE=0
PROFILE_PATH=""
for a in "$@"; do
  if [ "$NEED_PATH" -eq 1 ]; then
    PROFILE_PATH="$a"
    mkdir -p "$PROFILE_PATH"
    HAS_PROFILE=1
    NEED_PATH=0
    continue
  fi
  case "$a" in
    --profile=*|-profile=*) PROFILE_PATH="${a#*=}"; mkdir -p "$PROFILE_PATH"; HAS_PROFILE=1 ;;
    --profile|-profile) NEED_PATH=1; HAS_PROFILE=1 ;;
    -P|-ProfileManager) HAS_PROFILE=1 ;;
  esac
done

# Default run. Keep data in HOME/.varanis, away from Firefox. A first run
# moves the old Firegila profile when the new path does not exist.
if [ "$HAS_PROFILE" -eq 0 ]; then
  PROFILE_PATH="${HOME}/.varanis"
  LEGACY_PATH="${HOME}/.firegila"
  if [ ! -e "$PROFILE_PATH" ] && [ -d "$LEGACY_PATH" ]; then
    mv "$LEGACY_PATH" "$PROFILE_PATH" 2>/dev/null || true
  fi
  mkdir -p "$PROFILE_PATH"
  set -- --profile "$PROFILE_PATH" "$@"
fi

# A product update rebuilds the startup cache once. Only the cache directory
# is removed. Preferences and personal data stay.
PRODUCT="$(cat "$DIR/varanis.version" 2>/dev/null || true)"
if [ -n "$PRODUCT" ] && [ -n "$PROFILE_PATH" ]; then
  MARKER="$PROFILE_PATH/.varanis-version"
  SEEN="$(cat "$MARKER" 2>/dev/null || true)"
  if [ "$SEEN" != "$PRODUCT" ]; then
    rm -rf "$PROFILE_PATH/startupCache"
    printf '%s\n' "$PRODUCT" > "$MARKER" 2>/dev/null || true
  fi
fi

exec "$DIR/firefox" --class Varanis --name Varanis "$@"
