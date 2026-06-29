"""Certificate handling for nuv."""

from __future__ import annotations

import ssl
import urllib.request
import urllib.error
from dataclasses import dataclass

from nuv.core.config import NuvConfig


@dataclass
class CheckResult:
    ok: bool
    message: str


def system_certs_enabled(cfg: NuvConfig) -> bool:
    return cfg.system_certs or cfg.native_tls


def pip_truststore_args(cfg: NuvConfig) -> list[str]:
    if system_certs_enabled(cfg):
        return ["--use-feature=truststore"]
    return []


def check_tls(cfg: NuvConfig, url: str = "https://pypi.org") -> CheckResult:
    try:
        ctx = ssl.create_default_context()
        req = urllib.request.Request(url, method="HEAD")
        with urllib.request.urlopen(req, timeout=10, context=ctx):
            pass
        return CheckResult(ok=True, message="OK")
    except urllib.error.URLError as exc:
        return CheckResult(ok=False, message=str(exc.reason))
    except Exception as exc:
        return CheckResult(ok=False, message=str(exc))
