#!/bin/sh
# Fast checks for a change. The full suite is check-ui.py with no arguments.
set -eu
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
python3 -m py_compile scripts/*.py
python3 scripts/check-ui.py --quick
