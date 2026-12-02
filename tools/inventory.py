"""Take stock of a folder of raw data before any of it goes near the brain.

Why: you cannot plan an import you have not measured. This walks one folder
(an email export, a notes archive, a drive dump) and writes a one-page
manifest: how many files of each type, how big, the largest files, and exact
duplicates. The manifest is the source's record in the brain. The raw files
stay where they are (see INGEST.md, steps 1 and 8).

Usage:
    python tools/inventory.py <folder> --name <short-name>            # print the manifest
    python tools/inventory.py <folder> --name <short-name> --write    # save context/sources/<short-name>.md

--write never replaces an existing manifest, because that file also holds
your progress notes.

Standard library only. Reads file names, sizes and bytes on this computer.
Sends nothing anywhere.
"""
from __future__ import annotations

import argparse
import hashlib
import sys
from collections import defaultdict
from datetime import date
from pathlib import Path

BRAIN = Path(__file__).resolve().parents[1]
LARGEST = 15


def scan(folder: Path) -> list[dict]:
    """One row per file: path relative to the folder, extension, size in bytes."""
    folder = Path(folder)
    rows = []
    for path in sorted(folder.rglob("*")):
        try:
            if not path.is_file():
                continue
            size = path.stat().st_size
        except OSError:
            continue
        rows.append({"path": path.relative_to(folder).as_posix(), "ext": path.suffix.lower() or "(none)", "bytes": size})
    return rows


def by_type(rows: list[dict]) -> dict[str, dict]:
    out: dict[str, dict] = defaultdict(lambda: {"files": 0, "bytes": 0})
    for row in rows:
        out[row["ext"]]["files"] += 1
        out[row["ext"]]["bytes"] += row["bytes"]
    return dict(out)


def _digest(path: Path) -> str:
    h = hashlib.sha1()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def duplicates(rows: list[dict], folder: Path) -> list[list[str]]:
    """Groups of files with identical contents. Only files that share a size are read."""
    same_size: dict[int, list[str]] = defaultdict(list)
    for row in rows:
        if row["bytes"] > 0:
            same_size[row["bytes"]].append(row["path"])
    groups = []
    for paths in same_size.values():
        if len(paths) < 2:
            continue
        same_content: dict[str, list[str]] = defaultdict(list)
        for rel in paths:
            try:
                same_content[_digest(Path(folder) / rel)].append(rel)
            except OSError:
                continue
        groups += [sorted(g) for g in same_content.values() if len(g) > 1]
    return sorted(groups)


def human(n: int) -> str:
    value = float(n)
    for unit in ("bytes", "KB", "MB", "GB"):
        if value < 1024 or unit == "GB":
            return f"{int(value)} {unit}" if unit == "bytes" else f"{value:.1f} {unit}"
        value /= 1024
    return f"{n} bytes"


def render(name: str, folder: Path, rows: list[dict], dup_groups: list[list[str]], today: str) -> str:
    total = sum(r["bytes"] for r in rows)
    types = sorted(by_type(rows).items(), key=lambda kv: -kv[1]["bytes"])
    largest = sorted(rows, key=lambda r: -r["bytes"])[:LARGEST]
    spare = sum(len(g) - 1 for g in dup_groups)
    lines = [
        f"# Source: {name}",
        "",
        f"**Created:** {today}",
        f"**Last verified:** {today}",
        "**Status:** not started",
        "",
        "## Where the raw data lives",
        "",
        f"- **Folder on this computer:** `{Path(folder).resolve().as_posix()}`",
        "- **Backed up at:** (fill in. The brain does not back up raw data.)",
        "- **Where it came from:** (the app or account, and the date you exported it)",
        "- **Covers:** (date range, and whose data it is)",
        "",
        "## What is in it",
        "",
        f"{len(rows):,} files, {human(total)} in total. Counted {today} by `tools/inventory.py`.",
        "",
        "| Type | Files | Size |",
        "|---|---|---|",
    ]
    lines += [f"| {ext} | {info['files']:,} | {human(info['bytes'])} |" for ext, info in types]
    lines += ["", f"### Largest {len(largest)} files", ""]
    lines += [f"- `{r['path']}` ({human(r['bytes'])})" for r in largest]
    lines += ["", "### Exact duplicates", ""]
    if dup_groups:
        lines.append(f"{len(dup_groups)} group(s) of identical files, {spare} spare copies. Process one file from each group.")
        lines += [f"- {' = '.join(f'`{p}`' for p in group)}" for group in dup_groups[:20]]
        if len(dup_groups) > 20:
            lines.append(f"- ...and {len(dup_groups) - 20} more groups.")
    else:
        lines.append("None found.")
    lines += [
        "",
        "## Plan",
        "",
        "- **Worth importing:** (which parts answer questions you ask an AI)",
        "- **Skipping, and why:** (what stays out)",
        "- **Never goes in the brain from this source:** (passwords, other people's private details, anything under an NDA)",
        "",
        "## Progress",
        "",
        "| Batch or part | Converted to text | Distilled | Notes filed in | Checked by you |",
        "|---|---|---|---|---|",
        "| | | | | |",
        "",
        "## Decisions and problems",
        "",
        "(Date each line.)",
        "",
    ]
    return "\n".join(lines)


def write_manifest(target: Path, text: str) -> bool:
    """Create the manifest. Returns False, and writes nothing, when one already exists."""
    target = Path(target)
    if target.exists():
        return False
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")
    return True


def main() -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    parser = argparse.ArgumentParser(description="Write a one-page manifest for a folder of raw data.")
    parser.add_argument("folder")
    parser.add_argument("--name", required=True, help="short lowercase name, such as gmail-2015-2024")
    parser.add_argument("--write", action="store_true", help="save to context/sources/<name>.md")
    args = parser.parse_args()

    folder = Path(args.folder)
    if not folder.is_dir():
        print(f"Not a folder: {folder}")
        return 2
    rows = scan(folder)
    text = render(args.name, folder, rows, duplicates(rows, folder), date.today().isoformat())
    if not args.write:
        print(text)
        return 0
    target = BRAIN / "context" / "sources" / f"{args.name}.md"
    if not write_manifest(target, text):
        print(f"Kept the existing manifest at {target}. Nothing was written.")
        return 1
    print(f"Wrote {target}")
    print("Next: add a line for it to context/sources/_INDEX.md, then fill in the Plan section.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
