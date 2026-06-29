"""Tests for proxy resolution."""

import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from nuv.core.proxy import (
    normalize_proxy_url,
    resolve_proxy_env,
    _parse_windows_proxy_server,
    _windows_proxy_override_to_no_proxy,
)


class TestNormalizeProxyUrl(unittest.TestCase):
    def test_adds_http_scheme(self):
        self.assertEqual(normalize_proxy_url("proxy.company.com:8080"), "http://proxy.company.com:8080")

    def test_preserves_existing_scheme(self):
        self.assertEqual(normalize_proxy_url("http://proxy.company.com:8080"), "http://proxy.company.com:8080")

    def test_preserves_https_scheme(self):
        self.assertEqual(normalize_proxy_url("https://proxy.company.com:8080"), "https://proxy.company.com:8080")

    def test_strips_whitespace(self):
        self.assertEqual(normalize_proxy_url("  proxy.company.com:8080  "), "http://proxy.company.com:8080")

    def test_empty_returns_empty(self):
        self.assertEqual(normalize_proxy_url(""), "")


class TestParseWindowsProxyServer(unittest.TestCase):
    def test_simple_format(self):
        result = _parse_windows_proxy_server("proxy.company.com:8080")
        self.assertEqual(result["HTTP_PROXY"], "http://proxy.company.com:8080")
        self.assertEqual(result["HTTPS_PROXY"], "http://proxy.company.com:8080")

    def test_keyed_format(self):
        result = _parse_windows_proxy_server("http=proxy.company.com:8080;https=proxy.company.com:8080")
        self.assertEqual(result["HTTP_PROXY"], "http://proxy.company.com:8080")
        self.assertEqual(result["HTTPS_PROXY"], "http://proxy.company.com:8080")

    def test_http_only_fills_https(self):
        result = _parse_windows_proxy_server("http=proxy.company.com:8080")
        self.assertIn("HTTP_PROXY", result)
        self.assertIn("HTTPS_PROXY", result)


class TestWindowsProxyOverride(unittest.TestCase):
    def test_converts_local(self):
        result = _windows_proxy_override_to_no_proxy("<local>;.company.com")
        self.assertIn("localhost", result)
        self.assertIn(".company.com", result)

    def test_semicolon_to_comma(self):
        result = _windows_proxy_override_to_no_proxy("host1;host2;host3")
        self.assertIn(",", result)


class TestResolveProxyEnv(unittest.TestCase):
    def test_explicit_proxy(self):
        result = resolve_proxy_env("http://proxy:8080", None)
        self.assertEqual(result["HTTP_PROXY"], "http://proxy:8080")
        self.assertEqual(result["HTTPS_PROXY"], "http://proxy:8080")

    def test_no_proxy_is_set(self):
        result = resolve_proxy_env("http://proxy:8080", "localhost,127.0.0.1")
        self.assertEqual(result["NO_PROXY"], "localhost,127.0.0.1")
        self.assertEqual(result["no_proxy"], "localhost,127.0.0.1")

    def test_env_proxy_fallback(self):
        with patch.dict(os.environ, {"HTTPS_PROXY": "http://env.proxy:3128"}, clear=False):
            with patch("nuv.core.proxy.get_os_proxy", return_value={}):
                result = resolve_proxy_env(None, None)
        self.assertEqual(result.get("HTTPS_PROXY"), "http://env.proxy:3128")

    def test_proxy_none_uses_os_detection(self):
        fake_proxy = {"HTTP_PROXY": "http://os.proxy:8080", "HTTPS_PROXY": "http://os.proxy:8080"}
        with patch("nuv.core.proxy.get_os_proxy", return_value=fake_proxy):
            result = resolve_proxy_env(None, None)
        self.assertEqual(result.get("HTTP_PROXY"), "http://os.proxy:8080")

    def test_auto_uses_os_detection(self):
        fake_proxy = {"HTTP_PROXY": "http://auto.proxy:8080", "HTTPS_PROXY": "http://auto.proxy:8080"}
        with patch("nuv.core.proxy.get_os_proxy", return_value=fake_proxy):
            result = resolve_proxy_env("auto", None)
        self.assertEqual(result.get("HTTP_PROXY"), "http://auto.proxy:8080")


if __name__ == "__main__":
    unittest.main()
