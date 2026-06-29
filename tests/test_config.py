"""Tests for config system."""

import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch
import tempfile

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from nuv.core.config import load_config, DEFAULT_VENV, DEFAULT_TIMEOUT, DEFAULT_RETRIES


class TestConfigDefaults(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()
        self.root = Path(self.tmpdir)

    def test_defaults(self):
        cfg = load_config(self.root)
        self.assertEqual(cfg.project_root, self.root)
        self.assertEqual(cfg.venv_path, self.root / DEFAULT_VENV)
        self.assertIsNone(cfg.index_url)
        self.assertFalse(cfg.system_certs)
        self.assertFalse(cfg.native_tls)
        self.assertIsNone(cfg.proxy)
        self.assertEqual(cfg.timeout, DEFAULT_TIMEOUT)
        self.assertEqual(cfg.retries, DEFAULT_RETRIES)

    def test_cli_overrides_defaults(self):
        cfg = load_config(
            self.root,
            cli_index_url="https://pypi.company.com/simple",
            cli_system_certs=True,
            cli_proxy="http://proxy:8080",
            cli_verbose=True,
        )
        self.assertEqual(cfg.index_url, "https://pypi.company.com/simple")
        self.assertTrue(cfg.system_certs)
        self.assertEqual(cfg.proxy, "http://proxy:8080")
        self.assertTrue(cfg.verbose)

    def test_native_tls_implies_system_certs(self):
        cfg = load_config(self.root, cli_native_tls=True)
        self.assertTrue(cfg.native_tls)
        self.assertTrue(cfg.system_certs)

    def test_cli_venv_path(self):
        cfg = load_config(self.root, cli_venv=".custom-venv")
        self.assertEqual(cfg.venv_path, self.root / ".custom-venv")

    def test_cli_timeout(self):
        cfg = load_config(self.root, cli_timeout=30)
        self.assertEqual(cfg.timeout, 30)


class TestEnvVarOverrides(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()
        self.root = Path(self.tmpdir)

    def test_nuv_index_url_env(self):
        with patch.dict(os.environ, {"NUV_INDEX_URL": "https://corp.pypi/simple"}):
            cfg = load_config(self.root)
        self.assertEqual(cfg.index_url, "https://corp.pypi/simple")

    def test_nuv_system_certs_env(self):
        with patch.dict(os.environ, {"NUV_SYSTEM_CERTS": "true"}):
            cfg = load_config(self.root)
        self.assertTrue(cfg.system_certs)

    def test_nuv_proxy_env(self):
        with patch.dict(os.environ, {"NUV_PROXY": "http://proxy:3128"}):
            cfg = load_config(self.root)
        self.assertEqual(cfg.proxy, "http://proxy:3128")

    def test_cli_overrides_env(self):
        with patch.dict(os.environ, {"NUV_INDEX_URL": "https://env.pypi/simple"}):
            cfg = load_config(self.root, cli_index_url="https://cli.pypi/simple")
        self.assertEqual(cfg.index_url, "https://cli.pypi/simple")

    def test_nuv_venv_env(self):
        with patch.dict(os.environ, {"NUV_VENV": ".env-venv"}):
            cfg = load_config(self.root)
        self.assertEqual(cfg.venv_path, self.root / ".env-venv")


class TestProjectConfigFile(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()
        self.root = Path(self.tmpdir)

    def test_pyproject_tool_nuv(self):
        pyproject = self.root / "pyproject.toml"
        pyproject.write_text(
            '[tool.nuv]\nproxy = "http://proj.proxy:8080"\nsystem-certs = true\n',
            encoding="utf-8",
        )
        cfg = load_config(self.root)
        self.assertEqual(cfg.proxy, "http://proj.proxy:8080")
        self.assertTrue(cfg.system_certs)

    def test_nuv_config_toml(self):
        nuv_dir = self.root / ".nuv"
        nuv_dir.mkdir()
        (nuv_dir / "config.toml").write_text(
            '[network]\nproxy = "http://cfg.proxy:8080"\n',
            encoding="utf-8",
        )
        cfg = load_config(self.root)
        self.assertEqual(cfg.proxy, "http://cfg.proxy:8080")

    def test_cli_overrides_project_config(self):
        pyproject = self.root / "pyproject.toml"
        pyproject.write_text(
            '[tool.nuv]\nproxy = "http://proj.proxy:8080"\n',
            encoding="utf-8",
        )
        cfg = load_config(self.root, cli_proxy="http://cli.proxy:8080")
        self.assertEqual(cfg.proxy, "http://cli.proxy:8080")


if __name__ == "__main__":
    unittest.main()
