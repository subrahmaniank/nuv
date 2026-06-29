"""Tests for environment (venv) management."""

import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from nuv.core.env import venv_python, venv_scripts_dir


class TestVenvPathsWindows(unittest.TestCase):
    def test_venv_python_windows(self):
        with patch("nuv.core.env.is_windows", return_value=True):
            result = venv_python(Path("/project/.venv"))
        self.assertEqual(result, Path("/project/.venv/Scripts/python.exe"))

    def test_venv_scripts_dir_windows(self):
        with patch("nuv.core.env.is_windows", return_value=True):
            result = venv_scripts_dir(Path("/project/.venv"))
        self.assertEqual(result, Path("/project/.venv/Scripts"))


class TestVenvPathsUnix(unittest.TestCase):
    def test_venv_python_unix(self):
        with patch("nuv.core.env.is_windows", return_value=False):
            result = venv_python(Path("/project/.venv"))
        self.assertEqual(Path(result), Path("/project/.venv/bin/python"))

    def test_venv_scripts_dir_unix(self):
        with patch("nuv.core.env.is_windows", return_value=False):
            result = venv_scripts_dir(Path("/project/.venv"))
        self.assertEqual(result, Path("/project/.venv/bin"))


class TestIsVenvValid(unittest.TestCase):
    def test_invalid_when_python_missing(self):
        from nuv.core.env import is_venv_valid
        with patch("nuv.core.env.is_windows", return_value=False):
            result = is_venv_valid(Path("/nonexistent/.venv"))
        self.assertFalse(result)


if __name__ == "__main__":
    unittest.main()
