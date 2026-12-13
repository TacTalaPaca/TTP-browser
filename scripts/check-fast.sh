#!/bin/sh
# Fast checks for a change. The full suite is check-ui.py with no arguments.
set -eu
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
python3 -m py_compile scripts/*.py
if command -v ruff >/dev/null 2>&1; then
  ruff check scripts/*.py
else
  echo "check-fast: ruff not found, skipping Python lint" >&2
fi
python3 scripts/check-ui.py --quick
