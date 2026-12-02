#!/bin/bash
# Shared lock for the sync hooks, plus the one place that works out where the
# brain is.
#
# Why a lock: several sessions can be open at once, and each one syncs after
# every reply. Two pushing at the same instant fail with "cannot lock ref".
# mkdir is atomic, so it works as a lock on Windows (Git Bash), macOS and Linux.
#
# Usage: source this file, then `acquire_lock || exit 0` and `release_lock`.

# The brain's top folder: two levels up from this hooks folder.
brain_root() { (cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd); }

# Seconds since a path was last changed. GNU stat first, then the macOS form.
_age_of() {
    local then
    then=$(stat -c %Y "$1" 2>/dev/null || stat -f %m "$1" 2>/dev/null || date +%s)
    echo $(( $(date +%s) - then ))
}

acquire_lock() {
    local gitdir i
    gitdir=$(git -C "$1" rev-parse --absolute-git-dir 2>/dev/null) || return 1
    BRAIN_LOCK="$gitdir/brain-sync.lock"
    for i in $(seq 1 15); do
        if mkdir "$BRAIN_LOCK" 2>/dev/null; then
            trap 'rmdir "$BRAIN_LOCK" 2>/dev/null' EXIT
            return 0
        fi
        # A lock older than 2 minutes was left by a crashed run: clear it.
        if (( $(_age_of "$BRAIN_LOCK") > 120 )); then rmdir "$BRAIN_LOCK" 2>/dev/null; continue; fi
        sleep 1
    done
    return 1
}

release_lock() { rmdir "$BRAIN_LOCK" 2>/dev/null; trap - EXIT; }

# The branch this copy tracks (main on a new repo).
brain_branch() { git -C "$1" symbolic-ref --quiet --short HEAD 2>/dev/null || echo main; }
