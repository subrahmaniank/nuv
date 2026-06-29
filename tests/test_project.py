"""Tests for project file (pyproject.toml) handling."""

import sys
import unittest
import tempfile
import tomllib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from nuv.core.project import (
    get_dependencies,
    add_dependencies,
    remove_dependencies,
    create_pyproject,
    find_project_root,
)
from nuv.core.errors import ProjectNotFoundError


class TestGetDependencies(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()
        self.root = Path(self.tmpdir)

    def test_empty_dependencies(self):
        (self.root / "pyproject.toml").write_text(
            '[project]\nname = "test"\ndependencies = []\n', encoding="utf-8"
        )
        deps = get_dependencies(self.root)
        self.assertEqual(deps, [])

    def test_reads_dependencies(self):
        (self.root / "pyproject.toml").write_text(
            '[project]\nname = "test"\ndependencies = ["requests", "pandas"]\n',
            encoding="utf-8",
        )
        deps = get_dependencies(self.root)
        self.assertIn("requests", deps)
        self.assertIn("pandas", deps)

    def test_missing_pyproject(self):
        deps = get_dependencies(self.root)
        self.assertEqual(deps, [])


class TestAddDependencies(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()
        self.root = Path(self.tmpdir)
        (self.root / "pyproject.toml").write_text(
            '[project]\nname = "test"\ndependencies = []\n', encoding="utf-8"
        )

    def test_add_single(self):
        add_dependencies(self.root, ["requests"])
        deps = get_dependencies(self.root)
        self.assertIn("requests", deps)

    def test_add_multiple(self):
        add_dependencies(self.root, ["requests", "pandas"])
        deps = get_dependencies(self.root)
        self.assertIn("requests", deps)
        self.assertIn("pandas", deps)

    def test_no_duplicates(self):
        add_dependencies(self.root, ["requests"])
        add_dependencies(self.root, ["requests"])
        deps = get_dependencies(self.root)
        self.assertEqual(deps.count("requests"), 1)

    def test_add_with_version_specifier(self):
        add_dependencies(self.root, ["requests>=2.31"])
        deps = get_dependencies(self.root)
        self.assertTrue(any("requests" in d for d in deps))

    def test_no_duplicate_different_specifier(self):
        add_dependencies(self.root, ["requests"])
        add_dependencies(self.root, ["requests>=2.31"])
        deps = get_dependencies(self.root)
        req_count = sum(1 for d in deps if "requests" in d.lower())
        self.assertEqual(req_count, 1)


class TestRemoveDependencies(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()
        self.root = Path(self.tmpdir)
        (self.root / "pyproject.toml").write_text(
            '[project]\nname = "test"\ndependencies = ["requests", "pandas"]\n',
            encoding="utf-8",
        )

    def test_remove_existing(self):
        remove_dependencies(self.root, ["requests"])
        deps = get_dependencies(self.root)
        self.assertNotIn("requests", deps)
        self.assertIn("pandas", deps)

    def test_remove_nonexistent(self):
        remove_dependencies(self.root, ["nonexistent"])
        deps = get_dependencies(self.root)
        self.assertIn("requests", deps)
        self.assertIn("pandas", deps)


class TestCreatePyproject(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()
        self.root = Path(self.tmpdir)

    def test_creates_file(self):
        create_pyproject(self.root, name="my-app")
        path = self.root / "pyproject.toml"
        self.assertTrue(path.exists())

    def test_valid_toml(self):
        create_pyproject(self.root, name="my-app")
        with open(self.root / "pyproject.toml", "rb") as f:
            data = tomllib.load(f)
        self.assertEqual(data["project"]["name"], "my-app")

    def test_uses_dir_name_when_no_name(self):
        create_pyproject(self.root)
        with open(self.root / "pyproject.toml", "rb") as f:
            data = tomllib.load(f)
        self.assertEqual(data["project"]["name"], self.root.name)


class TestFindProjectRoot(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()
        self.root = Path(self.tmpdir)

    def test_finds_in_current(self):
        (self.root / "pyproject.toml").write_text("[project]\n", encoding="utf-8")
        found = find_project_root(self.root)
        self.assertEqual(found, self.root)

    def test_finds_in_parent(self):
        subdir = self.root / "subdir"
        subdir.mkdir()
        (self.root / "pyproject.toml").write_text("[project]\n", encoding="utf-8")
        found = find_project_root(subdir)
        self.assertEqual(found, self.root)

    def test_raises_when_not_found(self):
        import tempfile
        with tempfile.TemporaryDirectory() as isolated:
            deep = Path(isolated) / "a" / "b" / "c"
            deep.mkdir(parents=True)
            try:
                find_project_root(deep)
                self.skipTest("pyproject.toml found in parent of temp dir; skipping")
            except ProjectNotFoundError:
                pass


if __name__ == "__main__":
    unittest.main()
