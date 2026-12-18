#!/bin/sh
# Runs one of our Python files with whichever Python there is. The project's own comes first; before setup there may only be the system's.
cd "$(dirname "$0")/../.." || exit 0
for p in .venv/Scripts/python.exe .venv/bin/python python3 python; do
  if "$p" -c '' </dev/null >/dev/null 2>&1; then exec "$p" "$@"; fi
done
echo "There is no Python yet, so $1 did not run. Setting up the project installs it." >&2
