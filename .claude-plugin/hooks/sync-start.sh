#!/bin/bash
# Session start: pull the latest brain from your git host before the session
# begins, so every computer starts from the same files.
# Failures go to logs/sync-start.log (ignored by git). They are logged, never
# swallowed, and never block the session.

source "$(dirname "${BASH_SOURCE[0]}")/sync-lock.sh"
BRAIN="$(brain_root)"
LOG_DIR="$BRAIN/logs"
LOG="$LOG_DIR/sync-start.log"
mkdir -p "$LOG_DIR"

timestamp() { date +"%Y-%m-%d %H:%M:%S"; }
logline()   { echo "$(timestamp) $1" >> "$LOG"; }

cd "$BRAIN" || { logline "cd failed: $BRAIN"; exit 0; }

# A brain with no remote yet (first hour of setup) has nothing to pull.
if ! git remote get-url origin >/dev/null 2>&1; then
    logline "no remote named origin yet, nothing pulled"
    echo "Brain loaded."
    exit 0
fi

# Share the stop hook's lock, so a session starting up never pulls while
# another session is in the middle of a push.
if ! acquire_lock "$BRAIN"; then
    logline "skipped pull: another sync was running"
    echo "Brain loaded."
    exit 0
fi

BRANCH="$(brain_branch "$BRAIN")"

# Set aside local edits for the pull. Only stash when a tracked file changed:
# `git stash push` reports success when there is nothing to stash (new files
# don't count), and the pop then logs a false failure.
STASHED=0
if [[ -n $(git status --porcelain --untracked-files=no 2>/dev/null) ]]; then
    if git stash push -m "sync-start auto-stash" 2>>"$LOG" >/dev/null; then
        STASHED=1
    fi
fi

if git pull --ff-only origin "$BRANCH" 2>>"$LOG" >>"$LOG"; then
    logline "pulled origin/$BRANCH"
else
    logline "pull failed (network? sign-in? this copy and the remote have both changed?)"
fi

if [[ "$STASHED" -eq 1 ]]; then
    git stash pop 2>>"$LOG" >/dev/null || logline "stash pop failed: your edits are safe in 'git stash list'"
fi

release_lock
echo "Brain loaded."
exit 0
