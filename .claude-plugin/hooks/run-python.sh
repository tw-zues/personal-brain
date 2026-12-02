#!/bin/bash
# Portable Python launcher.
#
# Picks whichever Python actually runs on this computer. Checking PATH is not
# enough: Windows ships a "python3" stub that only prints "Python was not
# found". So each candidate is asked for its version, and only one that
# answers is used.
#
# Usage: bash run-python.sh <script.py> [args...]

try() {
    command -v "$1" >/dev/null 2>&1 || return 1
    "$1" --version >/dev/null 2>&1 || return 1
    return 0
}

# Print text as UTF-8. Without this, Windows uses an older encoding that
# cannot print some characters, and a hook that prints one crashes silently.
export PYTHONUTF8=1
export PYTHONIOENCODING=utf-8

for candidate in python python3 py; do
    if try "$candidate"; then
        exec "$candidate" "$@"
    fi
done

echo "[personal-brain] no working Python found on PATH" >&2
exit 0
