#!/usr/bin/env bash
# md -> PDF wrapper retained from kkstoryline (macOS / Linux convenience).
#
#   ./md2pdf.sh <report.md> [--output reports/new.pdf] [--serif] [--keep-html]
#   ./md2pdf.sh --check
#
# Locates an existing Python interpreter, without installing anything, then
# calls md2pdf.py. All capability checks and safety guards live in the .py,
# so `python3 md2pdf.py <target>` works identically without this wrapper.
set -euo pipefail

if [ $# -eq 0 ]; then
  echo "usage: $0 <report.md> [--output reports/new.pdf] [--serif] [--keep-html] | --check" >&2
  exit 2
fi

PY=""
for n in python3 python; do
  if command -v "$n" >/dev/null 2>&1; then PY="$n"; break; fi
done
if [ -z "$PY" ]; then
  echo "python not found. Install Python 3 (brew install python / apt install python3)." >&2
  exit 1
fi

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
exec "$PY" "$DIR/md2pdf.py" "$@"
