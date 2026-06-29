"""Tests for pip runner command construction."""

import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from nuv.core.config import NuvConfig
from nuv.core.pip_runner import (
    _build_pip_base,
    _build_index_args,
    _build_network_args,
    _build_cert_args,
)


def _make_cfg(**kwargs) -> NuvConfig:
    root = Path("/project")
    return NuvConfig(project_root=root, venv_path=root / ".venv", **kwargs)


class TestPipBase(unittest.TestCase):
    def test_uses_venv_python_windows(self):
        cfg = _make_cfg()
        with patch("nuv.core.pip_runner.venv_python") as mock_py:
            mock_py.return_value = Path(r"C:\project\.venv\Scripts\python.exe")
            cmd = _build_pip_base(cfg)
        self.assertEqual(cmd[0], r"C:\project\.venv\Scripts\python.exe")
        self.assertEqual(cmd[1:], ["-m", "pip"])

    def test_uses_venv_python_unix(self):
        cfg = _make_cfg()
        with patch("nuv.core.pip_runner.venv_python") as mock_py:
            mock_py.return_value = Path("/project/.venv/bin/python")
            cmd = _build_pip_base(cfg)
        self.assertEqual(Path(cmd[0]), Path("/project/.venv/bin/python"))

    def test_never_plain_pip(self):
        cfg = _make_cfg()
        with patch("nuv.core.pip_runner.venv_python") as mock_py:
            mock_py.return_value = Path("/project/.venv/bin/python")
            cmd = _build_pip_base(cfg)
        self.assertNotIn("pip", cmd[0])


class TestIndexArgs(unittest.TestCase):
    def test_no_index_url(self):
        cfg = _make_cfg()
        self.assertEqual(_build_index_args(cfg), [])

    def test_index_url(self):
        cfg = _make_cfg(index_url="https://pypi.company.com/simple")
        args = _build_index_args(cfg)
        self.assertIn("--index-url", args)
        self.assertIn("https://pypi.company.com/simple", args)

    def test_extra_index_url(self):
        cfg = _make_cfg(extra_index_urls=["https://extra.pypi.com/simple"])
        args = _build_index_args(cfg)
        self.assertIn("--extra-index-url", args)

    def test_trusted_host(self):
        cfg = _make_cfg(trusted_hosts=["pypi.company.com"])
        args = _build_index_args(cfg)
        self.assertIn("--trusted-host", args)
        self.assertIn("pypi.company.com", args)


class TestNetworkArgs(unittest.TestCase):
    def test_timeout(self):
        cfg = _make_cfg(timeout=30)
        args = _build_network_args(cfg)
        self.assertIn("--timeout", args)
        self.assertIn("30", args)

    def test_retries(self):
        cfg = _make_cfg(retries=5)
        args = _build_network_args(cfg)
        self.assertIn("--retries", args)
        self.assertIn("5", args)


class TestCertArgs(unittest.TestCase):
    def test_no_system_certs(self):
        cfg = _make_cfg(system_certs=False)
        args = _build_cert_args(cfg)
        self.assertEqual(args, [])

    def test_system_certs_adds_truststore(self):
        cfg = _make_cfg(system_certs=True)
        args = _build_cert_args(cfg)
        self.assertIn("--use-feature=truststore", args)

    def test_native_tls_adds_truststore(self):
        cfg = _make_cfg(system_certs=True, native_tls=True)
        args = _build_cert_args(cfg)
        self.assertIn("--use-feature=truststore", args)


if __name__ == "__main__":
    unittest.main()
