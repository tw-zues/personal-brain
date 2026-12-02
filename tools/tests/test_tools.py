"""Tests for the brain's helper tools. Run from the brain folder:

    python -m unittest discover -s tools/tests -v

Standard library only. Every test builds its own throwaway folder.
"""
from __future__ import annotations

import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / ".claude-plugin" / "hooks"))

import inventory  # noqa: E402
import split_text  # noqa: E402


def load_health():
    spec = importlib.util.spec_from_file_location("brain_health", ROOT / ".claude-plugin" / "hooks" / "brain_health.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class SplitText(unittest.TestCase):
    def test_short_text_stays_in_one_part(self):
        self.assertEqual(split_text.split_text("one\n\ntwo", 100), ["one\n\ntwo"])

    def test_breaks_between_paragraphs_and_loses_nothing(self):
        paragraphs = [f"paragraph {i} " + "x" * 40 for i in range(20)]
        text = "\n\n".join(paragraphs)
        parts = split_text.split_text(text, 200)
        self.assertGreater(len(parts), 1)
        self.assertTrue(all(len(p) <= 200 for p in parts))
        self.assertEqual("\n\n".join(parts), text)
        for part in parts:
            self.assertTrue(part.startswith("paragraph "), part[:20])

    def test_one_huge_line_is_cut_hard(self):
        parts = split_text.split_text("y" * 1000, 300)
        self.assertEqual([len(p) for p in parts], [300, 300, 300, 100])
        self.assertEqual("".join(parts), "y" * 1000)

    def test_refuses_to_write_parts_into_the_synced_brain(self):
        with tempfile.TemporaryDirectory() as tmp:
            brain = Path(tmp) / "brain"
            (brain / "context").mkdir(parents=True)
            self.assertFalse(split_text.safe_output_folder(brain / "context" / "parts", brain))
            self.assertTrue(split_text.safe_output_folder(brain / "raw" / "parts", brain))
            self.assertTrue(split_text.safe_output_folder(Path(tmp) / "elsewhere", brain))


class Inventory(unittest.TestCase):
    def make(self, tmp):
        src = Path(tmp) / "export"
        (src / "mail").mkdir(parents=True)
        (src / "mail" / "a.mbox").write_bytes(b"m" * 5000)
        (src / "notes.txt").write_text("hello", encoding="utf-8")
        (src / "copy-of-notes.txt").write_text("hello", encoding="utf-8")
        (src / "other.txt").write_text("world", encoding="utf-8")
        return src

    def test_counts_files_and_bytes_by_type(self):
        with tempfile.TemporaryDirectory() as tmp:
            rows = inventory.scan(self.make(tmp))
            by_type = inventory.by_type(rows)
            self.assertEqual(by_type[".txt"]["files"], 3)
            self.assertEqual(by_type[".mbox"]["bytes"], 5000)

    def test_finds_exact_duplicates_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = self.make(tmp)
            groups = inventory.duplicates(inventory.scan(src), src)
            self.assertEqual(len(groups), 1)
            self.assertEqual(sorted(groups[0]), ["copy-of-notes.txt", "notes.txt"])

    def test_manifest_names_the_source_and_starts_as_not_started(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = self.make(tmp)
            rows = inventory.scan(src)
            text = inventory.render("mail-export", src, rows, inventory.duplicates(rows, src), "2030-01-02")
            self.assertIn("# Source: mail-export", text)
            self.assertIn("**Created:** 2030-01-02", text)
            self.assertIn("**Status:** not started", text)
            self.assertIn("| .txt | 3 |", text)

    def test_never_overwrites_an_existing_manifest(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "mail-export.md"
            target.write_text("progress notes", encoding="utf-8")
            self.assertFalse(inventory.write_manifest(target, "new text"))
            self.assertEqual(target.read_text(encoding="utf-8"), "progress notes")


class IndexCheck(unittest.TestCase):
    def room(self, tmp, index_text, files):
        ctx = Path(tmp) / "context"
        room = ctx / "people"
        room.mkdir(parents=True)
        if index_text is not None:
            (room / "_INDEX.md").write_text(index_text, encoding="utf-8")
        for name in files:
            path = room / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("x", encoding="utf-8")
        return ctx

    def test_a_complete_index_has_no_problems(self):
        with tempfile.TemporaryDirectory() as tmp:
            ctx = self.room(tmp, "- **ana.md** - sister\n", ["ana.md", "_TEMPLATE.md"])
            self.assertEqual(load_health().index_problems(ctx), [])

    def test_reports_a_file_the_index_does_not_list(self):
        with tempfile.TemporaryDirectory() as tmp:
            ctx = self.room(tmp, "- **ana.md** - sister\n", ["ana.md", "ben.md"])
            found = load_health().index_problems(ctx)
            self.assertEqual(len(found), 1)
            self.assertIn("ben.md", found[0])

    def test_reports_an_index_line_whose_file_is_gone(self):
        with tempfile.TemporaryDirectory() as tmp:
            ctx = self.room(tmp, "- **ana.md** - sister\n- **gone.md** - old\n", ["ana.md"])
            found = load_health().index_problems(ctx)
            self.assertEqual(len(found), 1)
            self.assertIn("gone.md", found[0])

    def test_reports_a_room_with_no_index(self):
        with tempfile.TemporaryDirectory() as tmp:
            ctx = self.room(tmp, None, ["ana.md"])
            found = load_health().index_problems(ctx)
            self.assertEqual(len(found), 1)
            self.assertIn("no _INDEX.md", found[0])

    def test_archived_files_are_not_required_in_the_active_list(self):
        with tempfile.TemporaryDirectory() as tmp:
            ctx = self.room(tmp, "- **ana.md** - sister\n", ["ana.md", "_archived/old.md"])
            self.assertEqual(load_health().index_problems(ctx), [])

    def test_example_lines_inside_comments_are_ignored(self):
        with tempfile.TemporaryDirectory() as tmp:
            ctx = self.room(tmp, "- **ana.md** - sister\n<!-- - **example-name.md** - how to write a line -->\n", ["ana.md"])
            self.assertEqual(load_health().index_problems(ctx), [])

    def test_the_memory_room_uses_its_own_index_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            ctx = Path(tmp) / "context"
            (ctx / "memory").mkdir(parents=True)
            (ctx / "memory" / "MEMORY.md").write_text("- [A note](a-note.md)\n", encoding="utf-8")
            (ctx / "memory" / "a-note.md").write_text("x", encoding="utf-8")
            self.assertEqual(load_health().index_problems(ctx), [])


if __name__ == "__main__":
    unittest.main()
