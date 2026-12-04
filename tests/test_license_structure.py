import importlib.util
from pathlib import Path
import subprocess
import tempfile
import unittest

SPEC = importlib.util.spec_from_file_location(
    "license_structure", Path(__file__).resolve().parents[1] / "scripts/license_structure.py"
)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class LicenseStructure(unittest.TestCase):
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

    def fixture(self, name="LICENSE", content="synthetic license text", link=None):
        (self.root / name).write_text(content)
        (self.root / "README.md").write_text("[License](" + (link or name) + ")\n")
        self.commit()

    def test_linked_license(self):
        self.fixture()
        result = MODULE.inspect(str(self.root))
        self.assertTrue(result["structure_pass"])
        self.assertEqual(result["legal_compliance"], "not_assessed")

    def test_markdown_license(self):
        self.fixture("LICENSE.md", link="./LICENSE.md")
        self.assertTrue(MODULE.inspect(str(self.root))["structure_pass"])

    def test_missing_license(self):
        (self.root / "README.md").write_text("readme")
        self.commit()
        self.assertIn("missing_root_license", MODULE.inspect(str(self.root))["findings"])

    def test_empty_license(self):
        self.fixture(content=" ")
        self.assertIn("unreadable_or_empty_license", MODULE.inspect(str(self.root))["findings"])

    def test_duplicate_license(self):
        self.fixture()
        (self.root / "LICENSE.md").write_text("second")
        self.commit()
        self.assertIn("ambiguous_root_license", MODULE.inspect(str(self.root))["findings"])

    def test_wrong_link(self):
        self.fixture(link="https://example.invalid/LICENSE")
        self.assertIn("missing_explicit_readme_license_link", MODULE.inspect(str(self.root))["findings"])

    def test_ignores_uncommitted_changes(self):
        self.fixture()
        (self.root / "LICENSE").unlink()
        self.assertTrue(MODULE.inspect(str(self.root))["structure_pass"])

    def test_symlink_rejected(self):
        (self.root / "README.md").write_text("[License](LICENSE)")
        (self.root / "LICENSE").symlink_to("README.md")
        self.commit()
        self.assertIn("unreadable_or_empty_license", MODULE.inspect(str(self.root))["findings"])


if __name__ == "__main__":
    unittest.main()
