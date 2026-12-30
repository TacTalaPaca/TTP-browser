#!/usr/bin/env python3
# Patch compiled vendor and remoting name in firefox-bin.
# Usage: patch-appdata.py ROOT BUILD
from pathlib import Path

from omnijar import require_paths  # pyright: ignore[reportImplicitRelativeImport]

ROOT, BUILD = require_paths()
BIN = BUILD / "firefox-bin"


def patch(data, old, new):
    pattern = old + b"\x00"
    count = data.count(pattern)
    if count != 1:
        raise SystemExit(f"appdata: expected one {old!r} string, found {count}")
    index = data.find(pattern)
    replacement = new + b"\x00" * (len(pattern) - len(new))
    data[index:index + len(pattern)] = replacement


def main():
    if not BIN.exists():
        raise SystemExit(f"appdata: missing {BIN}")
    data = bytearray(BIN.read_bytes())
    # Vendor feeds the media player identity prefix. Keep the app name
    # string untouched: the user agent token is built from it.
    patch(data, b"Mozilla", b"Varanis")
    patch(data, b"firefox-esr", b"varanis")
    if data.count(b"Mozilla\x00") or data.count(b"firefox-esr\x00"):
        raise SystemExit("appdata: stock strings remain after patch")
    BIN.write_bytes(data)
    print("appdata: vendor and remoting name patched")


if __name__ == "__main__":
    main()
