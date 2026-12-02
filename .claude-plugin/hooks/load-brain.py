"""SessionStart hook: hand the session its map of the brain.

The brain loads as a pyramid, smallest piece first:

1. The core (AGENTS.md) loads through the import line in ~/.claude/CLAUDE.md,
   so it is always there in full. This hook does not send it.
2. This hook sends the next layer down: any health problems, the routing
   table from ARCHITECTURE.md, and where each room's _INDEX.md lives.
3. Indexes and files are read on demand, only when a task needs them.

Why so little: Claude Code shows only a short preview of hook text longer
than 10,000 characters. A hook that sends every index and a full file list
passes that limit once the brain has a few hundred files, and then almost
none of it arrives. Keep this layer small and let the session read the rest.

Portable: finds the brain from this file's own location. No user paths.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from _utils import brain_root, log, safe_exit

HOOK_TEXT_LIMIT = 10_000


def extract_routing_table(architecture_path: Path) -> str:
    """The "## Context Routing" section of ARCHITECTURE.md, up to the next "## " heading."""
    if not architecture_path.exists():
        return ""
    text = architecture_path.read_text(encoding="utf-8")
    match = re.search(r"(## Context Routing.*?)(?=\n## |\Z)", text, re.DOTALL)
    return match.group(1).strip() if match else ""


def core_is_imported(root: Path) -> bool:
    try:
        text = (Path.home() / ".claude" / "CLAUDE.md").read_text(encoding="utf-8")
    except Exception:
        return False
    return f"{root.name}/AGENTS.md" in text.replace("\\", "/")


def build(root: Path, with_health: bool = True) -> str:
    context_dir = root / "context"
    routing = extract_routing_table(root / "ARCHITECTURE.md")
    indexes = sorted(p.relative_to(root).as_posix() for p in context_dir.glob("*/_INDEX.md"))
    context = (
        f"=== YOUR BRAIN IS AT {root.as_posix()} ===\n"
        "Paths below are relative to that folder.\n\n"
        "=== CONTEXT ROUTING (match the task, then read only what it needs) ===\n"
        + routing
        + "\n\n=== ROOM INDEXES (read one when the routing table points to its room) ===\n"
        + "\n".join(f"- {f}" for f in indexes)
    )

    # Fallback: on a computer whose ~/.claude/CLAUDE.md doesn't import the
    # core yet, send the core too, as long as everything still fits.
    core_path = root / "AGENTS.md"
    if not core_is_imported(root) and core_path.exists():
        core = core_path.read_text(encoding="utf-8")
        if len(core) + len(context) + 1500 < HOOK_TEXT_LIMIT:
            context = "=== BRAIN CORE (AGENTS.md; this computer doesn't import it yet) ===\n" + core + "\n\n" + context

    if not with_health:
        return context
    # Health problems go first, where they are seen even if the rest is cut.
    try:
        import brain_health
        banner = brain_health.startup_banner(len(context))
        if banner:
            log("load-brain", "health: " + banner.splitlines()[0])
    except Exception as e:
        banner = f"=== BRAIN HEALTH: the health check itself failed ({type(e).__name__}: {e}) ===\n\n"
    return banner + context


def main() -> None:
    try:
        root = brain_root()
        context = build(root, with_health="--no-health" not in sys.argv)
        print(json.dumps({
            "hookSpecificOutput": {
                "hookEventName": "SessionStart",
                "additionalContext": context,
            }
        }))
        log("load-brain", f"sent {len(context):,} characters from {root}")
    except Exception as e:
        safe_exit("load-brain", e)


if __name__ == "__main__":
    main()
