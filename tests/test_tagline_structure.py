import importlib.util
from pathlib import Path
import subprocess
import tempfile
import unittest

SPEC = importlib.util.spec_from_file_location(
    "tagline_structure", Path(__file__).resolve().parents[1] / "scripts/tagline_structure.py"
)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)
TAG = "Synthetic purpose. Synthetic control."

class TaglineStructure(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.git("init", "-q")
        self.git("config", "user.name", "Synthetic")
        self.git("config", "user.email", "synthetic@example.invalid")

    def git(self, *args):
        subprocess.run(["git", "-C", str(self.root), *args], check=True, capture_output=True)

    def commit(self):
        self.git("add", "-A")
        self.git("commit", "-qm", "synthetic fixture")

    def fixture(self, content, path="README.md"):
        target = self.root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
        self.commit()

    def inspect(self, path="README.md", expected=TAG):
        return MODULE.inspect(str(self.root), path, expected)

    def test_plain(self):
        self.fixture(TAG + "\n")
        self.assertTrue(self.inspect()["structure_pass"])

    def test_bold(self):
        self.fixture("**" + TAG + "**\n")
        self.assertTrue(self.inspect()["structure_pass"])

    def test_label(self):
        self.fixture("**Signature tagline:** " + TAG + "\n")
        self.assertTrue(self.inspect()["structure_pass"])

    def test_nested_monorepo(self):
        self.fixture(TAG, "apps/example/README.md")
        self.assertTrue(self.inspect("apps/example/README.md")["structure_pass"])

    def test_wrong(self):
        self.fixture(TAG.lower())
        self.assertEqual(self.inspect()["finding"], "tagline_missing_or_different")

    def test_duplicate(self):
        self.fixture(TAG + "\n\n" + TAG)
        self.assertEqual(self.inspect()["finding"], "ambiguous_repeated_tagline")

    def test_uncommitted_ignored(self):
        self.fixture("different")
        (self.root / "README.md").write_text(TAG)
        self.assertFalse(self.inspect()["structure_pass"])

    def test_fence_ignored(self):
        fence = chr(96) * 3
        self.fixture(fence + "\n" + TAG + "\n" + fence + "\n")
        self.assertFalse(self.inspect()["structure_pass"])

    def test_comment_ignored(self):
        self.fixture("<!--\n" + TAG + "\n-->\n")
        self.assertFalse(self.inspect()["structure_pass"])

    def test_symlink_rejected(self):
        (self.root / "actual.md").write_text(TAG)
        (self.root / "README.md").symlink_to("actual.md")
        self.commit()
        self.assertEqual(self.inspect()["finding"], "document_missing_or_unreadable")

    def test_missing_document(self):
        self.fixture(TAG, "other.md")
        self.assertEqual(self.inspect()["finding"], "document_missing_or_unreadable")

    def test_path_validation(self):
        for path in ("../README.md", "/README.md", "apps/../README.md", "*.md", "README.txt"):
            with self.subTest(path=path), self.assertRaises(ValueError):
                self.inspect(path)

    def test_expected_validation(self):
        for value in ("", " " + TAG, TAG + "\n", "x" * 513, "line\u2028break"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                self.inspect(expected=value)

    def test_invalid_utf8(self):
        (self.root / "README.md").write_bytes(b"\xff")
        self.commit()
        self.assertEqual(self.inspect()["finding"], "document_missing_or_unreadable")

    def test_bounded_blob(self):
        self.fixture("x" * (128 * 1024 + 1))
        self.assertEqual(self.inspect()["finding"], "document_missing_or_unreadable")

if __name__ == "__main__":
    unittest.main()
