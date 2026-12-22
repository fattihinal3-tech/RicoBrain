import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from ricobrain import ReadOnlyVault, recall, save


class RecallTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(dir=".")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def test_no_overwrite(self):
        a = save(self.root, "One", "first")
        b = save(self.root, "One", "second")
        self.assertNotEqual(a, b)
        self.assertIn("first", a.read_text(encoding="utf-8"))

    def test_turkish_and_multiword(self):
        save(self.root, "İZMİR", "Işık")
        self.assertEqual(len(recall(self.root, "ışık izmir")), 1)
        self.assertFalse(recall(self.root, "izmir rain"))

    def test_turkish_ascii_fallback(self):
        (self.root / "Gezi").mkdir()
        (self.root / "Gezi/Plan.md").write_text("# Plan\nÖnce\nİzmir ışık\nSonra\n", encoding="utf-8")
        (self.root / "Tarz.md").write_text("# Şık\n", encoding="utf-8")
        (self.root / "Sıklık.md").write_text("# Sıklık\nSık görüşme\n", encoding="utf-8")
        command = [sys.executable, "-m", "ricobrain", "--vault", str(self.root)]
        query = ["brief", "izmir isik", "-r", "--words", "--context", "1"]
        default = subprocess.run([*command, *query], capture_output=True, encoding="utf-8", check=True)
        self.assertEqual(default.stdout, "No matches.\n")
        brief = subprocess.check_output([*command, *query, "--turkish-ascii"], encoding="utf-8")
        self.assertIn("> Önce\n> İzmir ışık\n> Sonra", brief)
        self.assertIn("[[Gezi/Plan]] (lines 2–4)", brief)
        search = subprocess.check_output(
            [*command, "search", "sık", "--words", "--turkish-ascii"], encoding="utf-8")
        self.assertEqual(search.splitlines(), ["Sıklık.md:2 | Sıklık | Sık görüşme"])

    def test_any_term_uses_turkish_ascii_only_when_no_note_matches(self):
        (self.root / "a.md").write_text("# Ödeme", encoding="utf-8")
        (self.root / "b.md").write_text("# Budget", encoding="utf-8")
        command = [sys.executable, "-m", "ricobrain", "--vault", str(self.root),
                   "search", "--any", "--turkish-ascii"]
        fallback = subprocess.check_output([*command, "odeme"], encoding="utf-8")
        ordinary = subprocess.check_output([*command, "budget odeme"], encoding="utf-8")
        self.assertEqual(fallback.splitlines(), ["a.md:1 | Ödeme | # Ödeme"])
        self.assertEqual(ordinary.splitlines(), ["b.md:1 | Budget | # Budget"])

    def test_title_priority(self):
        save(self.root, "Notes", "tea")
        save(self.root, "Tea", "green")
        self.assertEqual(recall(self.root, "tea")[0][2], "Tea")

    def test_brief(self):
        path = save(self.root, "Plan", "Ship Friday")
        output = subprocess.check_output(
            [sys.executable, "-m", "ricobrain", "--vault", str(self.root), "brief", "ship"],
            text=True)
        self.assertIn(f"[[{path.stem}]]", output)
        self.assertIn("Ship Friday", output)

    def test_existing_markdown(self):
        (self.root / "sample.md").write_text("# Recipe\nMint", encoding="utf-8")
        self.assertEqual(recall(self.root, "mint")[0][1], "sample.md")

    def test_nested_duplicate_names(self):
        for folder in ["Travel", "Work", ".hidden"]:
            (self.root / folder).mkdir()
            (self.root / folder / "Plan.md").write_text("# Plan\n\nİzmir\nİzmir gezi", encoding="utf8")
        self.assertFalse(recall(self.root, "izmir"))
        hits = recall(self.root, "izmir gezi", recursive=True)
        self.assertEqual({hit[1] for hit in hits}, {"Travel/Plan.md", "Work/Plan.md"})
        self.assertTrue(all(hit[4] == 4 for hit in hits))

    def test_utf8_nested_brief(self):
        (self.root / "Gezi").mkdir()
        (self.root / "Gezi/Plan.md").write_text("# Plan\n\nİzmir ışık", encoding="utf8")
        output = subprocess.check_output(
            [sys.executable, "-m", "ricobrain", "--vault", str(self.root), "brief", "izmir", "-r"],
            encoding="utf8")
        self.assertIn("[[Gezi/Plan]] (line 3)", output)
        self.assertIn("İzmir ışık", output)

    def test_title_only_source(self):
        save(self.root, "Tea", "Use green leaves")
        self.assertEqual(recall(self.root, "tea")[0][3:], ("Use green leaves", 5))

    def test_whole_words_path_ranking_and_any(self):
        (self.root / "plant.md").write_text("# Garden", encoding="utf-8")
        (self.root / "plan.md").write_text("# Decisions", encoding="utf-8")
        (self.root / "notes.md").write_text("# Notes\nplan", encoding="utf-8")
        (self.root / "travel.md").write_text("# İZMİR plan", encoding="utf-8")
        ordered = recall(self.root, "plan izmir", words=True, any_term=True)
        self.assertEqual([hit[1] for hit in ordered], ["travel.md", "plan.md", "notes.md"])
        self.assertEqual(len(recall(self.root, "plan izmir", words=True)), 1)
        self.assertEqual(len(recall(self.root, "plant", words=True)), 1)
        self.assertEqual(len(recall(self.root, "plan")), 4)

    def test_context_matches_original_lines(self):
        note = self.root / "sample.md"
        note.write_text("# Plan\nBefore\n  İzmir ışık\nAfter\n", encoding="utf-8")
        output = subprocess.check_output(
            [sys.executable, "-m", "ricobrain", "--vault", str(self.root),
             "brief", "izmir", "--context", "1"], encoding="utf-8")
        self.assertIn("> Before\n>   İzmir ışık\n> After", output)
        self.assertIn("[[sample]] (lines 2–4)", output)

    def test_demo_leaves_selected_vault_alone(self):
        output = subprocess.check_output(
            [sys.executable, "-m", "ricobrain", "--vault", str(self.root), "demo"],
            encoding="utf-8")
        self.assertIn("Ship Friday after tests.", output)
        self.assertEqual(list(self.root.iterdir()), [])

    def run_cli(self, *args, data=None):
        return subprocess.run(
            [sys.executable, "-m", "ricobrain", "--vault", str(self.root), *args],
            input=data, capture_output=True)

    def test_stdin_preserves_multiline_utf8(self):
        text = "İzmir\r\nCuma günü\r\n"
        result = self.run_cli("add", "Plan", "--stdin", data=text.encode("utf-8"))
        self.assertEqual(result.returncode, 0, result.stderr)
        path, = self.root.glob("*.md")
        self.assertTrue(path.read_text(encoding="utf-8").endswith("\n\nİzmir\nCuma günü\n"))
        self.assertNotIn("İzmir".encode(), result.stdout)

    def test_reject_invalid_input_before_write(self):
        for args, data in [(("add", "Plan", "--stdin"), b"\xff"),
                           (("add", "Plan", "body", "--stdin"), b"other"),
                           (("add", "bad\ntitle", "body"), None)]:
            result = self.run_cli(*args, data=data)
            self.assertEqual(result.returncode, 2)
            self.assertNotIn(b"Traceback", result.stderr)
        self.assertFalse(list(self.root.iterdir()))

    def test_render_untrusted_text(self):
        note = self.root / "draft#1.md"
        note.write_text("# Plan\u202e\nİzmir \x1b [sample] <text>", encoding="utf8")
        for command in ("brief", "search"):
            result = self.run_cli(command, "izmir")
            self.assertEqual(result.returncode, 0)
            self.assertNotIn(b"\x1b", result.stdout)
            self.assertNotIn("\u202e".encode(), result.stdout)
        brief = self.run_cli("brief", "izmir").stdout.decode()
        self.assertIn(r"\[sample\] \<text\>", brief)
        self.assertIn("Source: draft#1.md (line 2)", brief)

    def test_normal_cli_and_unreadable_note(self):
        (self.root / "invalid.md").write_bytes(b"\xff")
        result = self.run_cli("add", "Plan", "Ship Friday")
        self.assertEqual(result.returncode, 0)
        result = self.run_cli("brief", "Friday")
        self.assertIn(b"Ship Friday", result.stdout)
        self.assertIn(b"Skipped unreadable note", result.stderr)

    def test_recursive_search_skips_hidden_and_linked_entries(self):
        hidden = self.root / ".private.md"
        hidden.write_text("Private example", encoding="utf8")
        self.assertFalse(recall(self.root, "private", recursive=True))
        try:
            (self.root / "alias.md").symlink_to(hidden.resolve())
        except OSError:
            self.skipTest("Symlink creation unavailable")
        self.assertFalse(recall(self.root, "private", recursive=True))


class ReadOnlyVaultTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(dir=".")
        self.addCleanup(folder.cleanup)
        self.base = Path(folder.name).resolve()
        self.root = self.base / "notes"
        self.root.mkdir()
        self.outside = self.base / "outside.md"
        self.outside.write_text("# Outside\noutside marker", encoding="utf8")
        (self.root / "Gezi").mkdir()
        self.inside = self.root / "Gezi" / "Plan.md"
        self.inside.write_text("# Plan\n\nİzmir ışık", encoding="utf8")
        self.vault = ReadOnlyVault(self.root)

    def test_fixed_read_only_search(self):
        before = {p: p.read_bytes() for p in self.base.rglob("*.md")}
        options = {"recursive": True, "words": True, "context": 1}
        hits = self.vault.search("izmir ışık", **options)
        self.assertEqual(hits, recall(self.root, "izmir ışık", **options))
        self.assertEqual([hit[1] for hit in hits], ["Gezi/Plan.md"])
        for query in ("outside marker", "../outside.md", str(self.outside)):
            self.assertEqual(self.vault.search(query, recursive=True), [])
        with self.assertRaises(TypeError):
            self.vault.search("outside marker", root=self.base)
        self.assertFalse(hasattr(self.vault, "save"))
        self.assertEqual({p: p.read_bytes() for p in self.base.rglob("*.md")}, before)

    def test_replaced_root_requires_restart(self):
        self.root.rename(self.base / "old-notes")
        self.root.mkdir()
        with self.assertRaises(OSError):
            self.vault.search("izmir")

    def test_hard_link_is_excluded(self):
        os.link(self.outside, self.root / "linked.md")
        self.assertEqual(self.vault.search("outside marker"), [])

    def test_symbolic_links_are_excluded(self):
        outside_dir = self.base / "adjacent"
        outside_dir.mkdir()
        (outside_dir / "note.md").write_text("# Outside\noutside marker", encoding="utf8")
        try:
            (self.root / "linked.md").symlink_to(self.outside)
            (self.root / "linked-dir").symlink_to(outside_dir, target_is_directory=True)
        except OSError:
            self.skipTest("Symlink creation unavailable")
        self.assertEqual(self.vault.search("outside marker", recursive=True), [])
