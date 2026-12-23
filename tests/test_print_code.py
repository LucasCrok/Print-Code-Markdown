import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from app import exporter


ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "Print_code.py"


class ExportTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.output = self.root / "output.txt"

    def add(self, name, content="example"):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content.encode("utf-8") if isinstance(content, str) else content)
        return path

    def export(self, extensions="", gitignore=False):
        stats = exporter.export(self.root, self.output, exporter.parse_extensions(extensions), gitignore)
        text = self.output.read_bytes().decode("utf-8")
        self.assertEqual(len(text), stats.characters)
        return stats, text

    def test_subtrees_first_and_no_self_inclusion(self):
        for name in ("e", "folder/f", "a", "folder/b", "c", "folder/D"):
            self.add(name)
        stats, text = self.export()
        self.assertEqual(stats.included, 6)
        self.assertIn("├── folder/\n│   ├── b\n│   ├── D\n│   └── f\n├── a\n├── c\n└── e", text)
        self.assertEqual([s for s in text.splitlines() if s.startswith("## ")],
                         ["## `folder/b`", "## `folder/D`", "## `folder/f`", "## `a`", "## `c`", "## `e`"])
        self.assertEqual(text, self.export()[1])
        self.assertNotIn("output.txt", text)

    def test_source_preservation_and_nested_fences(self):
        source = "\r\n# comment\r\nimport os\r\nfrom x import y\r\n  # indented  \r\n\r\n"
        guide = "from the start\npackage example\n````md\n```py\n```\n````"
        self.add("src/main.PY", source)
        self.add("guide.md", guide)
        self.add("other.txt")
        stats, text = self.export(".py, MD")
        self.assertEqual(stats.lines, 12)
        self.assertIn("## `src/main.PY`\n\n```python\n" + source + "```", text)
        self.assertTrue(text.endswith("`````markdown\n" + guide + "\n`````"))
        self.assertNotIn("other.txt", text)

    def test_exclusions_apply_to_tree_and_body(self):
        for name in ("node_modules/x", "src/build/x", ".venv/x", ".git/config", ".env",
                     ".env.local", "credentials.json", "id_ed25519", "key.pem", "img.png"):
            self.add(name, "excluded")
        self.add("unknown.bin", b"excluded\0data")
        self.add("invalid.txt", b"excluded\xff")
        self.add("key.txt", "-----BEGIN " + "OPENSSH PRIVATE KEY-----\nexcluded")
        self.add("app.py", "print('ok')")
        stats, text = self.export()
        self.assertEqual((stats.included, stats.skipped, stats.excluded_dirs), (1, 9, 4))
        self.assertIn("└── app.py\n", text)
        self.assertNotIn("excluded", text)
        self.assertNotIn("src/", text)

    @unittest.skipUnless(shutil.which("git"), "requires Git")
    def test_optional_gitignore_with_nested_rules_and_negation(self):
        self.add(".gitignore", "*.log\n!keep.log\n")
        self.add("sub/.gitignore", "private.py\n")
        for name in ("sub/private.py", "debug.log", "keep.log", "sub/file name.py"):
            self.add(name)
        stats, text = self.export("log py", gitignore=True)
        self.assertEqual(stats.included, 2)
        self.assertIn("keep.log", text)
        self.assertIn("sub/file name.py", text)
        self.assertNotIn("private.py", text)
        self.assertNotIn("debug.log", text)
        self.assertEqual(self.export("log py")[0].included, 4)
        self.assertFalse((self.root / ".git").exists())

    def test_failed_or_empty_export_preserves_previous_output(self):
        self.add("output.txt", "previous")
        self.add("app.py")
        stats = exporter.export(self.root, self.output, {".js"}, False)
        self.assertEqual(stats.included, 0)
        with self.assertRaises(FileNotFoundError):
            exporter.export(self.root / "missing", self.output, set(), False)
        with patch("app.exporter.shutil.copyfileobj", side_effect=OSError("disk full")):
            with self.assertRaises(OSError):
                exporter.export(self.root, self.output, set(), False)
        self.assertEqual(self.output.read_text(), "previous")
        self.assertEqual(set(self.root.iterdir()), {self.output, self.root / "app.py"})

    def test_summary_is_console_only(self):
        self.add("app_main.py")
        result = subprocess.run(
            [sys.executable, "-X", "utf8", CLI], cwd=self.root,
            input=f'"{self.root}"\npy\nn\n', encoding="utf-8", capture_output=True, check=True,
        )
        self.assertIn("Files included: 1", result.stdout)
        self.assertIn("Estimated tokens", result.stdout)
        text = self.output.read_text(encoding="utf-8")
        self.assertIn("## `app_main.py`", text)
        self.assertNotIn("Estimated tokens", text)

    def test_command_line_export_and_multipart_extensions(self):
        self.add("My Project/src/__init__.py")
        self.add("My Project/app.spec.ts")
        self.add("My Project/app.ts")
        subprocess.run(
            [sys.executable, CLI, "My Project", "-e", "*.PY", ".spec.ts", "--no-gitignore"],
            cwd=self.root, stdin=subprocess.DEVNULL, capture_output=True, check=True,
        )
        text = self.output.read_text(encoding="utf-8")
        self.assertIn("## `src/__init__.py`", text)
        self.assertIn("## `app.spec.ts`", text)
        self.assertNotIn("app.ts", text)

    def test_retry_invalid_path_without_git(self):
        self.add("src/main.py")
        result = subprocess.run(
            [sys.executable, "-X", "utf8", CLI], cwd=self.root,
            input="missing\nsrc\n*.py\n", encoding="utf-8", capture_output=True, check=True,
            env={**os.environ, "PATH": ""},
        )
        self.assertIn("try again", result.stdout)
        self.assertIn("Git unavailable", result.stdout)
        self.assertIn("Files included: 1", result.stdout)

    @unittest.skipUnless(os.name == "nt", "Windows launcher")
    def test_drop_folder_on_launcher(self):
        tool = self.root / "tool folder"
        tool.mkdir()
        shutil.copy(ROOT / "Print.bat", tool)
        shutil.copy(CLI, tool)
        shutil.copytree(ROOT / "app", tool / "app", ignore=shutil.ignore_patterns("__pycache__"))
        self.add("My Project/main.py")
        self.add("My Project/notes.md")
        subprocess.run(
            ["cmd.exe", "/d", "/c", "call", str(tool / "Print.bat"), str(self.root / "My Project")],
            cwd=self.root, input=b"py\n\n\n", capture_output=True, check=True, timeout=15,
        )
        text = (tool / "output.txt").read_text(encoding="utf-8")
        self.assertIn("## `main.py`", text)
        self.assertNotIn("notes.md", text)
        self.assertFalse(self.output.exists())


if __name__ == "__main__":
    unittest.main()
