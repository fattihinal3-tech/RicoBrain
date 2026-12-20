import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from ricobrain import recall, save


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

    def test_title_priority(self):
        save(self.root, "Notes", "tea")
        save(self.root, "Tea", "green")
        self.assertEqual(recall(self.root, "tea")[0][2], "Tea")

    def test_brief(self):
        path = save(self.root, "Plan", "Ship Friday")
        output = subprocess.check_output(
            [sys.executable, "ricobrain.py", "--vault", str(self.root), "brief", "ship"],
            text=True)
        self.assertIn(f"[[{path.stem}]]", output)
        self.assertIn("Ship Friday", output)

    def test_existing_markdown(self):
        (self.root / "sample.md").write_text("# Recipe\nMint", encoding="utf-8")
        self.assertEqual(recall(self.root, "mint")[0][1], "sample.md")
