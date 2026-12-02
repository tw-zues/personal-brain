"""Brain health check: is every part of the brain actually working?

Why: every hook is built to fail silently (exit 0) so it never blocks a
session. That also means a broken hook can stay broken for weeks without
anyone noticing. This check reads the brain's own files and logs and says
what is wrong.

Two ways to use it:
- Automatic: load-brain.py calls startup_banner() at session start and puts
  any problems at the very top of the startup text.
- On demand: python .claude-plugin/hooks/brain_health.py
  (prints every check as OK or PROBLEM)

Checks only read files and git state. No network calls, no AI calls, free.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path

HOOKS_DIR = Path(__file__).resolve().parent
BRAIN = HOOKS_DIR.parents[1]
HOOK_TEXT_LIMIT = 10_000   # Claude Code shows only a short preview of hook text longer than this
RECENT = timedelta(days=3)
BIG_FILE_BYTES = 5 * 1024 * 1024
INBOX_ENTRIES = 50
ROOM_FILES = 50
# Scripts that are not hooks themselves, or that are optional (capture.py is off by default).
NOT_REGISTERED_ON_PURPOSE = {"_utils.py", "run-python.sh", "brain_health.py", "sync-lock.sh", "capture.py"}

Result = tuple[str, bool, str]


def _settings() -> dict:
    try:
        return json.loads((Path.home() / ".claude" / "settings.json").read_text(encoding="utf-8"))
    except Exception:
        return {}


def _settings_commands() -> list[str]:
    cmds = []
    for groups in (_settings().get("hooks") or {}).values():
        for group in groups:
            for h in group.get("hooks", []):
                cmds.append(h.get("command", ""))
    return cmds


def _recent_lines(path: Path, pattern: str) -> list[str]:
    """Lines matching pattern whose leading timestamp is within RECENT."""
    if not path.exists():
        return []
    cutoff = datetime.now() - RECENT
    rx = re.compile(pattern, re.I)
    out = []
    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()[-4000:]
    except Exception:
        return []
    for line in lines:
        m = re.match(r"(\d{4}-\d\d-\d\d)[T ](\d\d:\d\d:\d\d)", line)
        if not m or not rx.search(line):
            continue
        try:
            when = datetime.fromisoformat(f"{m.group(1)}T{m.group(2)}")
        except ValueError:
            continue
        if when >= cutoff:
            out.append(line.strip())
    return out


def check_registration() -> list[Result]:
    cmds = _settings_commands()
    mine = [c for c in cmds if BRAIN.name in c.replace("\\", "/")]
    if not mine:
        return [("Hooks registered", False,
                 "No hooks for this brain in ~/.claude/settings.json, so nothing loads or syncs automatically. See SETUP.md, step 5.")]
    results: list[Result] = []
    joined = "\n".join(mine)
    for script in sorted(HOOKS_DIR.glob("*")):
        if script.suffix not in {".py", ".sh"} or script.name in NOT_REGISTERED_ON_PURPOSE:
            continue
        if script.name not in joined:
            results.append((f"{script.name} registered", False,
                            f"{script.name} is in the hooks folder but not registered in ~/.claude/settings.json, so it never runs."))
            continue
        if script.suffix == ".py":
            try:
                compile(script.read_text(encoding="utf-8"), str(script), "exec")
            except SyntaxError as e:
                results.append((f"{script.name} works", False, f"{script.name} has a syntax error (line {e.lineno}), so it fails every time."))
                continue
        results.append((f"{script.name} registered", True, ""))
    for cmd in mine:
        for p in re.findall(r'"([^"]+\.(?:py|sh|json))"', cmd):
            if not Path(p).exists():
                results.append(("Registered file exists", False, f"settings.json points to {p}, which doesn't exist."))
    return results


def check_startup_size(startup_chars: int | None) -> list[Result]:
    if startup_chars is None:
        return []
    ok = startup_chars <= HOOK_TEXT_LIMIT
    return [("Startup text fits", ok, "" if ok else
             f"Startup text is about {startup_chars:,} characters. Over {HOOK_TEXT_LIMIT:,}, Claude Code shows only a short "
             "preview, so most of it never loads. Shorten the routing table in ARCHITECTURE.md.")]


def check_hook_errors() -> list[Result]:
    results = []
    for log in sorted((BRAIN / "logs").glob("*.log")):
        hits = _recent_lines(log, r"\berror\b")
        if hits:
            results.append((f"{log.stem} errors", False, f"{log.stem}: {len(hits)} error(s) in the last 3 days. Latest: {hits[-1][:160]}"))
    return results or [("Hook errors (last 3 days)", True, "")]


def _unrecovered(path: Path, bad: str, good: str) -> list[str]:
    """Failure lines from the last 3 days that come after the last success line."""
    lines = _recent_lines(path, bad + "|" + good)
    for i in range(len(lines) - 1, -1, -1):
        if re.search(good, lines[i]) and not re.search(bad, lines[i]):
            return [l for l in lines[i + 1:] if re.search(bad, l)]
    return [l for l in lines if re.search(bad, l)]


def check_sync() -> list[Result]:
    logs = BRAIN / "logs"
    bad = r"push failed|rebase-pull failed|pull failed|git add failed|cd failed|index\.lock|git commit failed"
    # Only failures logged after the last success count. A failure that has
    # since recovered should not keep raising an alarm.
    hits = (_unrecovered(logs / "sync-stop.log", bad, r"synced") +
            _unrecovered(logs / "sync-start.log", bad, r"pulled origin"))
    results: list[Result] = [("Sync to your git host", not hits,
                              "" if not hits else f"{len(hits)} sync failure(s) since the last successful sync. Latest: {hits[-1][:160]}")]
    skipped = _recent_lines(logs / "sync-stop.log", r"left out \(over")
    if skipped:
        results.append(("Large files", False,
                        f"The sync left out {len(skipped)} file(s) for being too big to push. Latest: {skipped[-1][:160]} "
                        "Move raw data out of the brain (INGEST.md, the three layers)."))
    try:
        out = subprocess.run(["git", "-C", str(BRAIN), "log", "@{upstream}..HEAD", "--format=%ct"],
                             capture_output=True, text=True, timeout=10)
        stamps = out.stdout.split() if out.returncode == 0 else []
        if stamps:
            age_h = (time.time() - int(stamps[-1])) / 3600
            ok = age_h < 2
            results.append(("Everything pushed", ok, "" if ok else
                            f"{len(stamps)} commit(s) are only on this computer, the oldest from {age_h:.0f} hours ago."))
    except Exception:
        pass
    return results


def check_core_import() -> list[Result]:
    """The core (AGENTS.md) should load through ~/.claude/CLAUDE.md in every session."""
    try:
        text = (Path.home() / ".claude" / "CLAUDE.md").read_text(encoding="utf-8")
    except Exception:
        text = ""
    ok = f"{BRAIN.name}/AGENTS.md" in text.replace("\\", "/") and (BRAIN / "AGENTS.md").exists()
    return [("Core loads every session", ok, "" if ok else
             f"~/.claude/CLAUDE.md doesn't import this brain's AGENTS.md, so the core may not load. See SETUP.md, step 4.")]


def check_memory() -> list[Result]:
    """Claude Code's built-in memory should save into the brain, so it syncs with everything else."""
    setting = _settings().get("autoMemoryDirectory", "")
    target = Path(setting.replace("~", str(Path.home()), 1)) if setting else None
    try:
        ok = bool(target) and target.resolve() == (BRAIN / "context" / "memory").resolve()
    except Exception:
        ok = False
    return [("Built-in memory saves to the brain", ok, "" if ok else
             "Claude Code's memory isn't pointed at this brain's context/memory folder (settings: autoMemoryDirectory), "
             "so memory notes stay on this computer and don't sync.")]


def index_problems(context_dir: Path) -> list[str]:
    """Rooms whose _INDEX.md and files have drifted apart.

    A room is any folder under context/. Files and folders that start with an
    underscore (_INDEX.md, _TEMPLATE.md, _archived/) are not required in the
    index. A subfolder with its own _INDEX.md is checked as its own room.
    """
    context_dir = Path(context_dir)
    found: list[str] = []
    if not context_dir.exists():
        return found
    rooms = [p for p in sorted(context_dir.rglob("*")) if p.is_dir() and not any(part.startswith("_") for part in p.relative_to(context_dir).parts)]
    # The memory room is indexed by MEMORY.md, which the AI tool maintains itself.
    rooms = [r for r in rooms if not (r / "MEMORY.md").exists()]
    indexed_rooms = {r for r in rooms if (r / "_INDEX.md").exists()}

    def owner(path: Path) -> Path | None:
        for parent in path.parents:
            if parent in indexed_rooms:
                return parent
            if parent == context_dir:
                return None
        return None

    for room in rooms:
        rel_room = room.relative_to(context_dir).as_posix()
        has_files = any(f.is_file() and f.suffix == ".md" and not f.name.startswith("_") for f in room.iterdir())
        if room not in indexed_rooms:
            if has_files and owner(room / "x") is None:
                found.append(f"context/{rel_room} has no _INDEX.md, so nothing tells the AI what is in it.")
            continue
        text = (room / "_INDEX.md").read_text(encoding="utf-8", errors="replace")
        text = re.sub(r"<!--.*?-->", "", text, flags=re.S)  # example lines in comments are not entries
        files = []
        for f in sorted(room.rglob("*.md")):
            rel = f.relative_to(room)
            if any(part.startswith("_") for part in rel.parts) or owner(f) != room:
                continue
            files.append(rel.as_posix())
        missing = [f for f in files if f not in text and Path(f).name not in text]
        if missing:
            shown = ", ".join(missing[:5]) + (f" and {len(missing) - 5} more" if len(missing) > 5 else "")
            found.append(f"context/{rel_room}/_INDEX.md does not list {len(missing)} file(s): {shown}.")
        listed = set(re.findall(r"\*\*([^*\n]+?\.md)\*\*", text))
        gone = sorted(n for n in listed if not n.startswith("_") and not (room / n).exists())
        if gone:
            found.append(f"context/{rel_room}/_INDEX.md lists file(s) that no longer exist: {', '.join(gone[:5])}.")
        if len(files) > ROOM_FILES and not any((d / "_INDEX.md").exists() for d in room.iterdir() if d.is_dir()):
            found.append(f"context/{rel_room} holds {len(files)} files under one index. Over {ROOM_FILES}, split it into "
                         "subfolders that each have their own _INDEX.md (ARCHITECTURE.md, Scaling).")
    return found


def check_indexes() -> list[Result]:
    found = index_problems(BRAIN / "context")
    return [("Indexes match the files", False, p) for p in found] or [("Indexes match the files", True, "")]


def check_inbox() -> list[Result]:
    inbox = BRAIN / "context" / "_inbox.md"
    if not inbox.exists():
        return []
    entries = len(re.findall(r"^## ", inbox.read_text(encoding="utf-8", errors="replace"), re.M))
    ok = entries <= INBOX_ENTRIES
    return [("Inbox is being filed", ok, "" if ok else
             f"context/_inbox.md holds {entries} unfiled entries. File them or delete them; an inbox nobody empties is a second, worse brain.")]


def check_big_files() -> list[Result]:
    big = []
    for f in (BRAIN / "context").rglob("*"):
        try:
            if f.is_file() and f.stat().st_size > BIG_FILE_BYTES:
                big.append(f"{f.relative_to(BRAIN).as_posix()} ({f.stat().st_size / 1048576:.0f} MB)")
        except OSError:
            continue
    ok = not big
    return [("No raw data in the brain", ok, "" if ok else
             f"{len(big)} file(s) over 5 MB under context/: {', '.join(big[:3])}. Raw data belongs outside the brain (INGEST.md).")]


CHECKS = (check_registration, check_hook_errors, check_sync, check_core_import, check_memory,
          check_indexes, check_inbox, check_big_files)


def all_checks(startup_chars: int | None = None) -> list[Result]:
    results: list[Result] = []
    for fn in CHECKS:
        try:
            results += fn()
        except Exception as e:
            results.append((fn.__name__, False, f"The check itself failed: {type(e).__name__}: {e}"))
    return results + check_startup_size(startup_chars)


def problems(startup_chars: int | None = None) -> list[str]:
    return [msg for _, ok, msg in all_checks(startup_chars) if not ok]


def startup_banner(startup_chars: int | None = None) -> str:
    found = problems(startup_chars)
    if not found:
        return ""
    lines = "\n".join(f"- {p}" for p in found[:6])
    more = f"\n- ...and {len(found) - 6} more." if len(found) > 6 else ""
    return (f"=== BRAIN HEALTH: {len(found)} problem(s) ===\n{lines}{more}\n"
            "Tell the user about these in one short line at the start of your first reply. "
            "Full report: python .claude-plugin/hooks/brain_health.py (run from the brain folder)\n\n")


def main() -> None:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    startup = None
    try:
        out = subprocess.run([sys.executable, str(HOOKS_DIR / "load-brain.py"), "--no-health"], input="{}",
                             capture_output=True, text=True, encoding="utf-8", timeout=30).stdout
        startup = len(json.loads(out)["hookSpecificOutput"]["additionalContext"])
    except Exception:
        pass
    results = all_checks(startup)
    bad = sum(1 for _, ok, _ in results if not ok)
    for label, ok, msg in results:
        print(f"{'OK     ' if ok else 'PROBLEM'}  {label}" + (f"\n         {msg}" if msg else ""))
    print(f"\n{bad} problem(s), {len(results) - bad} OK.")


if __name__ == "__main__":
    main()
