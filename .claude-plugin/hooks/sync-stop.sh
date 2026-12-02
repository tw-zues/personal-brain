#!/bin/bash
# After each reply (and before a long conversation is compacted): commit
# whatever changed in the brain and push it to your git host.
# Failures go to logs/sync-stop.log. Nothing here can block a session.
#
# Read this before you rely on it:
# - It commits EVERYTHING in the brain folder that .gitignore does not exclude.
#   Never put anything in the brain that should not be on your git host.
# - Files over BRAIN_MAX_FILE_MB (default 50) are left out of the commit and
#   logged. GitHub refuses any file over 100 MB, and one refused file blocks
#   every later push until it is removed from the commit.
# - When two computers change the same lines, this hook backs out, keeps your
#   commit on this computer, pushes nothing, and logs it. The health check
#   reports it at the next session start. Nothing merges two versions for you.
#
# Register it with "async": true so replies don't wait for git (SETUP.md, step 5).

source "$(dirname "${BASH_SOURCE[0]}")/sync-lock.sh"
BRAIN="$(brain_root)"
LOG_DIR="$BRAIN/logs"
LOG="$LOG_DIR/sync-stop.log"
MAX_MB="${BRAIN_MAX_FILE_MB:-50}"
mkdir -p "$LOG_DIR"

timestamp() { date +"%Y-%m-%d %H:%M:%S"; }
logline()   { echo "$(timestamp) $1" >> "$LOG"; }

# Claude Code sends session details on stdin; this hook doesn't need them.
cat >/dev/null

cd "$BRAIN" || { logline "cd failed: $BRAIN"; exit 0; }

# One sync at a time. If another sync still holds the lock after 15 seconds,
# skip quietly: these changes go out with that sync or with the next reply.
if ! acquire_lock "$BRAIN"; then
    logline "skipped: another sync was running"
    exit 0
fi

BRANCH="$(brain_branch "$BRAIN")"
HAS_REMOTE=0
git remote get-url origin >/dev/null 2>&1 && HAS_REMOTE=1

# Act when files changed, or when an earlier push failed and left commits behind.
UNPUSHED=0
if [[ "$HAS_REMOTE" -eq 1 ]]; then
    UNPUSHED=$(git rev-list --count "origin/$BRANCH..HEAD" 2>/dev/null || echo 0)
fi
if [[ -z $(git status --porcelain 2>/dev/null) && "$UNPUSHED" -eq 0 ]]; then
    exit 0
fi

STAMP=$(timestamp)
MACHINE=$(hostname)

if [[ -n $(git status --porcelain 2>/dev/null) ]]; then
    git add -A 2>>"$LOG" || { logline "git add failed"; exit 0; }

    # Size guard: take oversized files back out of this commit.
    LIMIT=$(( MAX_MB * 1024 * 1024 ))
    while IFS= read -r -d '' FILE; do
        [[ -f "$FILE" ]] || continue
        SIZE=$(wc -c < "$FILE" 2>/dev/null | tr -d ' ')
        if [[ -n "$SIZE" && "$SIZE" -gt "$LIMIT" ]]; then
            git reset -q HEAD -- "$FILE" 2>>"$LOG"
            logline "left out (over ${MAX_MB} MB): $FILE"
        fi
    done < <(git diff --cached --name-only -z --diff-filter=AM 2>/dev/null)

    if ! git diff --cached --quiet 2>/dev/null; then
        if ! git commit -q -m "brain-sync: $MACHINE @ $STAMP" 2>>"$LOG"; then
            logline "git commit failed"
            exit 0
        fi
    fi
fi

if [[ "$HAS_REMOTE" -eq 0 ]]; then
    logline "committed on this computer only: no remote named origin yet"
    exit 0
fi

# Bring in what other computers pushed. --autostash sets aside files that
# another session wrote between our `git add` and this pull.
# A pull that hits a conflict is undone at once, so the folder is never left
# half-merged with conflict markers in your files.
pull_rebase() {
    git pull --rebase --autostash origin "$BRANCH" 2>>"$LOG" >>"$LOG" && return 0
    git rebase --abort 2>>"$LOG" >/dev/null
    return 1
}
PULLED=1
if ! pull_rebase; then
    PULLED=0
    logline "rebase-pull failed: two computers changed the same lines. This computer's commit is kept and nothing was pushed. Fix: SETUP.md, Troubleshooting"
fi

# If the push is refused because another session pushed first, pull and try
# once more. "synced" is logged only when a push succeeded, so the health
# check can tell a failure that recovered from one that is stuck.
push_once() { git push origin "$BRANCH" 2>>"$LOG" >>"$LOG"; }
if [[ "$PULLED" -eq 1 ]] && push_once; then
    logline "synced: $MACHINE @ $STAMP"
elif [[ "$PULLED" -eq 1 ]] && pull_rebase && push_once; then
    logline "synced after retry: $MACHINE @ $STAMP"
else
    logline "push failed: the commit is on this computer only until the next successful sync"
fi

release_lock
exit 0
