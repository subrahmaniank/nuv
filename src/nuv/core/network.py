"""Network utilities and subprocess environment builder."""

from __future__ import annotations

import os
import urllib.request
import urllib.error
from dataclasses import dataclass

from nuv.core.config import NuvConfig
from nuv.core.proxy import resolve_proxy_env


@dataclass
class CheckResult:
    ok: bool
    message: str


def build_subprocess_env(cfg: NuvConfig) -> dict[str, str]:
    env = os.environ.copy()

    proxy_env = resolve_proxy_env(cfg.proxy, cfg.no_proxy)
    env.update(proxy_env)

    if cfg.no_proxy:
        env["NO_PROXY"] = cfg.no_proxy
        env["no_proxy"] = cfg.no_proxy

    env["PIP_DISABLE_PIP_VERSION_CHECK"] = "1"

    if cfg.index_url:
        env["PIP_INDEX_URL"] = cfg.index_url

    return env


def test_url(cfg: NuvConfig, url: str) -> CheckResult:
    try:
        env = build_subprocess_env(cfg)
        proxy_handler = urllib.request.ProxyHandler(
            {
                "http": env.get("HTTP_PROXY", ""),
                "https": env.get("HTTPS_PROXY", ""),
            }
        )
        opener = urllib.request.build_opener(proxy_handler)
        req = urllib.request.Request(url, method="HEAD")
        with opener.open(req, timeout=10):
            pass
        return CheckResult(ok=True, message="OK")
    except urllib.error.URLError as exc:
        return CheckResult(ok=False, message=str(exc.reason))
    except Exception as exc:
        return CheckResult(ok=False, message=str(exc))
