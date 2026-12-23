"""Exercise the actual Qt widgets offscreen. The CLI has no GUI dependencies."""

import tempfile
import unittest
from importlib.util import find_spec
from pathlib import Path
from unittest.mock import patch

from app import exporter


@unittest.skipUnless(find_spec("PySide6") and find_spec("pygments"), "desktop dependencies not installed")
class DesktopTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from app import gui

        cls.gui = gui
        cls.app = gui.QApplication(["test", "-platform", "offscreen"])
        cls.app.setStyle(gui.Controls("Fusion"))

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "Example"
        (self.root / "src").mkdir(parents=True)
        (self.root / "src/main.py").write_bytes(b"import math\r\n# testing\r\n")
        (self.root / "src/test.py").write_bytes(b"print('hello')")
        (self.root / "sample.md").write_bytes(b"```md\n<img src='file:///missing'>\n```")
        (self.root / ".env").write_bytes(b"do not include")
        self.win = self.gui.Window()
        self.addCleanup(self.win.close)
        self.win.show()
        self.win.open_project(self.root)
        self.wait_for_scan()

    def wait_for_scan(self):
        self.assertTrue(self.win.scan.wait(5000))
        self.app.processEvents()
        self.assertIsNone(self.win.scan)

    def test_preview_copy_save_match_cli(self):
        w = self.win
        expected = self.root.parent / "reference.txt"
        exporter.export(self.root, expected, set(), w.git)
        self.assertEqual(len(w.rows), 3)
        self.assertIn("<img src=", w.preview.toPlainText())
        self.assertNotIn("do not include", w.preview.toPlainText())
        raw = next(btn for btn, _ in w.buttons if btn.text().strip() == "Raw")
        raw.click()
        self.assertIn("````markdown", w.preview.toPlainText())
        w.toggle_theme()
        self.assertTrue(w.dark)
        w.copy_md.click()
        self.assertEqual(self.app.clipboard().text(), expected.read_bytes().decode())
        dest = self.root.parent / "bundle.md"
        with patch.object(self.gui.QFileDialog, "getSaveFileName", return_value=(str(dest), "")):
            w.save_as.click()
        self.assertEqual(dest.read_bytes(), expected.read_bytes())

    def test_selection_filter_and_reload(self):
        w = self.win
        w.tree.topLevelItem(0).setCheckState(0, self.gui.UNCHECKED)
        w.update_document()
        self.assertEqual([e.path.name for e in w.document.entries], ["sample.md"])
        w.all.click()
        w.update_document()
        self.assertEqual(len(w.document.entries), 3)
        w.all.click()
        w.update_document()
        self.assertFalse(w.copy_md.isEnabled())
        w.ext.setText("*.py")
        w.search.setText("main")
        w.update_document()
        w.all.click()
        w.update_document()
        self.assertEqual([e.path.name for e in w.document.entries], ["main.py"])
        (self.root / "src/main.py").write_bytes(b"changed")
        self.assertNotIn("changed", "".join(w.document.chunks()))
        w.reload()
        self.wait_for_scan()
        self.assertIn("changed", "".join(w.document.chunks()))
        w.search.clear()
        w.ext.clear()
        w.update_document()
        self.assertEqual([e.path.name for e in w.document.entries], ["main.py"])

    def test_file_token_estimates_follow_snapshot(self):
        w = self.win
        self.assertEqual(w.tree.topLevelItem(0).text(1), "")
        for entry, item in w.rows:
            length = len(w.project.read(entry))
            self.assertEqual(item.text(1), f"~{(length + 3) // 4:,}")
        w.rows[0][1].setCheckState(0, self.gui.UNCHECKED)
        (self.root / "src/main.py").write_text("x" * 8000, encoding="utf-8")
        w.reload()
        self.wait_for_scan()
        entry, item = w.rows[0]
        self.assertEqual(item.checkState(0), self.gui.UNCHECKED)
        self.assertEqual(item.text(1), f"~{(entry.characters + 3) // 4:,}")
        self.assertTrue(item.text(1).startswith("~2,"))

    def test_quick_save_replaces_only_the_default_output(self):
        w = self.win
        target = self.root / "output.txt"
        target.write_text("previous export", encoding="utf-8")
        with patch.object(self.gui.document, "QUICK_SAVE_PATH", target), \
                patch.object(self.gui.QFileDialog, "getSaveFileName") as dialog:
            w.ignore.setChecked(False)
            w.reload()
            self.wait_for_scan()
            self.assertNotIn(Path("output.txt"), [e.path for e in w.document.entries])
            w.ext.setText("py")
            w.rows[1][1].setCheckState(0, self.gui.UNCHECKED)
            w.update_document()
            self.assertEqual([e.path.name for e in w.document.entries], ["main.py"])
            w.quick_save.click()
            expected = "".join(w.document.chunks()).encode()
            self.assertEqual(target.read_bytes(), expected)
            w.rows[0][1].setCheckState(0, self.gui.UNCHECKED)
            w.update_document()
            self.assertFalse(w.quick_save.isEnabled())
            w.quick_save.click()
            self.assertEqual(target.read_bytes(), expected)
            dialog.assert_not_called()

    def test_short_preview_keeps_full_export(self):
        w = self.win
        w.ext.setText("md")
        w.update_document()
        _, shortened = w.document.preview(False, w.colors, limit=12)
        self.assertTrue(shortened)
        self.assertIn("<img src=", "".join(w.document.chunks()))
        self.assertNotIn("main.py", "".join(w.document.chunks()))
        w.search.setText("missing")
        w.update_document()
        self.assertFalse(w.save_as.isEnabled())
        self.assertFalse(w.copy_md.isEnabled())
