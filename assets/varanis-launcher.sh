#!/bin/sh
# Varanis launcher. Uses a separate profile from Firefox.
DIR="$(dirname "$(readlink -f "$0")")"
export MOZ_APP_LAUNCHER="$DIR/varanis"
export MOZ_DESKTOP_FILE_NAME="${MOZ_DESKTOP_FILE_NAME:-varanis}"
export PULSE_PROP="${PULSE_PROP:+$PULSE_PROP }application.name=Varanis application.icon_name=varanis"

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
    --profile=*|-profile=*) PROFILE_PATH="${a#*=}";
      if [ -z "$PROFILE_PATH" ]; then
        echo "varanis: empty profile path" >&2; exit 1
      fi
      mkdir -p "$PROFILE_PATH"; HAS_PROFILE=1 ;;
    --profile|-profile) NEED_PATH=1; HAS_PROFILE=1 ;;
    -P|-ProfileManager) HAS_PROFILE=1 ;;
  esac
done
if [ "$NEED_PATH" -eq 1 ]; then
  echo "varanis: --profile needs a path" >&2; exit 1
fi

# Default profile in HOME/.varanis, moved from the old Firegila path once.
if [ "$HAS_PROFILE" -eq 0 ]; then
  PROFILE_PATH="${HOME}/.varanis"
  LEGACY_PATH="${HOME}/.firegila"
  if [ ! -e "$PROFILE_PATH" ] && [ -d "$LEGACY_PATH" ]; then
    mv "$LEGACY_PATH" "$PROFILE_PATH" 2>/dev/null ||
      echo "varanis: could not move old profile $LEGACY_PATH" >&2
  fi
  mkdir -p "$PROFILE_PATH"
  set -- --profile "$PROFILE_PATH" "$@"
fi

# A product update rebuilds only the startup cache, once.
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
