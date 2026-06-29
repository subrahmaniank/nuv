"""Tests for CLI skeleton."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from nuv.cli import build_parser


class TestCLIParser(unittest.TestCase):
    def setUp(self):
        self.parser = build_parser()

    def test_no_args_returns_zero(self):
        from nuv.cli import main
        rc = main([])
        self.assertEqual(rc, 0)

    def test_init_subcommand(self):
        args = self.parser.parse_args(["init"])
        self.assertEqual(args.command, "init")

    def test_sync_subcommand(self):
        args = self.parser.parse_args(["sync"])
        self.assertEqual(args.command, "sync")

    def test_sync_locked(self):
        args = self.parser.parse_args(["sync", "--locked"])
        self.assertTrue(args.locked)

    def test_add_packages(self):
        args = self.parser.parse_args(["add", "requests", "pandas"])
        self.assertEqual(args.packages, ["requests", "pandas"])

    def test_remove_packages(self):
        args = self.parser.parse_args(["remove", "requests"])
        self.assertEqual(args.packages, ["requests"])

    def test_run_command(self):
        args = self.parser.parse_args(["run", "python", "-c", "print('hi')"])
        self.assertEqual(args.command, ["python", "-c", "print('hi')"])

    def test_global_flags(self):
        args = self.parser.parse_args([
            "--index-url", "https://corp.pypi/simple",
            "--system-certs",
            "--proxy", "auto",
            "--verbose",
            "sync",
        ])
        self.assertEqual(args.index_url, "https://corp.pypi/simple")
        self.assertTrue(args.system_certs)
        self.assertEqual(args.proxy, "auto")
        self.assertTrue(args.verbose)

    def test_native_tls_flag(self):
        args = self.parser.parse_args(["--native-tls", "sync"])
        self.assertTrue(args.native_tls)

    def test_doctor_subcommand(self):
        args = self.parser.parse_args(["doctor"])
        self.assertEqual(args.command, "doctor")

    def test_config_get(self):
        args = self.parser.parse_args(["config", "get", "proxy"])
        self.assertEqual(args.config_subcommand, "get")
        self.assertEqual(args.key, "proxy")

    def test_config_set(self):
        args = self.parser.parse_args(["config", "set", "proxy", "http://p:8080"])
        self.assertEqual(args.config_subcommand, "set")
        self.assertEqual(args.key, "proxy")
        self.assertEqual(args.value, "http://p:8080")


if __name__ == "__main__":
    unittest.main()
