#!/usr/bin/env python3
# Rename the media player D-Bus service in libxul.
# Usage: patch-mpris.py ROOT BUILD
from pathlib import Path

from omnijar import require_paths  # pyright: ignore[reportImplicitRelativeImport]

ROOT, BUILD = require_paths()
LIB = BUILD / "libxul.so"

PAIRS = (
    (b"org.mpris.MediaPlayer2.firefox", b"org.mpris.MediaPlayer2.varanis"),
    (b"/org/mpris/MediaPlayer2/firefox", b"/org/mpris/MediaPlayer2/varanis"),
)


def main():
    if not LIB.exists():
        raise SystemExit(f"mpris: missing {LIB}")
    data = bytearray(LIB.read_bytes())
    for old, new in PAIRS:
        if len(old) != len(new):
            raise SystemExit(f"mpris: length mismatch for {old!r}")
        count = data.count(old)
        if count != 1:
            raise SystemExit(f"mpris: expected one {old!r} string, found {count}")
        index = data.find(old)
        data[index:index + len(old)] = new
    for old, _new in PAIRS:
        if data.count(old):
            raise SystemExit(f"mpris: stock string remains: {old!r}")
    LIB.write_bytes(data)
    print("mpris: service name patched")


if __name__ == "__main__":
    main()
