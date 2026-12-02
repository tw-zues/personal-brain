"""Split one large text file into numbered parts an AI tool can read in one go.

Why: a chat export or a mailbox turned into text can be tens of megabytes.
No tool reads that in one request, and a tool that tries will quietly read
only the start. Splitting gives you parts you can work through one at a time
and tick off in the source's manifest (see INGEST.md, step 4).

Parts break between paragraphs where possible, then between lines, and only
cut a line when that single line is longer than a whole part. Nothing is
dropped: joining the parts gives back the original text.

Usage:
    python tools/split_text.py <big-file.txt> --out <folder> [--max-chars 150000]

Write the parts OUTSIDE the brain, or under the brain's ignored raw/ folder.
The script refuses anywhere else inside the brain, because the sync hook
would push every part to GitHub.

Standard library only. Reads and writes local files, nothing else.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

DEFAULT_MAX_CHARS = 150_000
BRAIN = Path(__file__).resolve().parents[1]


def _pieces(text: str, separator: str) -> list[str]:
    """Split on a separator and keep it attached to the start of each later piece."""
    raw = text.split(separator)
    return [raw[0]] + [separator + piece for piece in raw[1:]]


def _pack(pieces: list[str], max_chars: int, finer) -> list[str]:
    parts: list[str] = []
    current = ""
    for piece in pieces:
        if len(current) + len(piece) <= max_chars:
            current += piece
            continue
        if current:
            parts.append(current)
            current = ""
        if len(piece) <= max_chars:
            current = piece
        else:
            smaller = finer(piece)
            parts.extend(smaller[:-1])
            current = smaller[-1]
    if current:
        parts.append(current)
    return parts


def _hard_cut(text: str, max_chars: int) -> list[str]:
    return [text[i:i + max_chars] for i in range(0, len(text), max_chars)] or [""]


def split_text(text: str, max_chars: int = DEFAULT_MAX_CHARS) -> list[str]:
    """Return parts of at most max_chars characters.

    A separator that falls exactly on a break is left out of both parts, so
    "\\n\\n".join(parts) rebuilds text that was split between paragraphs.
    """
    if len(text) <= max_chars:
        return [text]

    def by_line(chunk: str) -> list[str]:
        return _pack(_pieces(chunk, "\n"), max_chars, lambda c: _hard_cut(c, max_chars))

    parts = _pack(_pieces(text, "\n\n"), max_chars, by_line)
    cleaned = [parts[0]]
    for part in parts[1:]:
        cleaned.append(part[2:] if part.startswith("\n\n") else part)
    return cleaned


def safe_output_folder(out: Path, brain: Path = BRAIN) -> bool:
    """False when the folder is inside the brain but not under its ignored raw/ folder."""
    out, brain = Path(out).resolve(), Path(brain).resolve()
    try:
        inside = out.relative_to(brain)
    except ValueError:
        return True
    return inside.parts[:1] == ("raw",)


def main() -> int:
    parser = argparse.ArgumentParser(description="Split a large text file into numbered parts.")
    parser.add_argument("file")
    parser.add_argument("--out", required=True, help="folder for the parts (outside the brain, or under raw/)")
    parser.add_argument("--max-chars", type=int, default=DEFAULT_MAX_CHARS)
    args = parser.parse_args()

    source, out = Path(args.file), Path(args.out)
    if not source.is_file():
        print(f"Not a file: {source}")
        return 2
    if not safe_output_folder(out):
        print(f"Refused: {out} is inside the brain and would sync to GitHub. Use a folder outside it, or raw/.")
        return 2
    text = source.read_text(encoding="utf-8", errors="replace")
    parts = split_text(text, args.max_chars)
    out.mkdir(parents=True, exist_ok=True)
    width = max(3, len(str(len(parts))))
    for number, part in enumerate(parts, 1):
        (out / f"{source.stem}.part-{number:0{width}d}.txt").write_text(part, encoding="utf-8")
    print(f"{len(text):,} characters in {source.name} -> {len(parts)} part(s) of up to {args.max_chars:,} in {out}")
    print("Next: note the part count in this source's manifest under context/sources/.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
