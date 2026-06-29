"""nuv doctor command."""

from __future__ import annotations

import sys

from nuv.core.config import NuvConfig
from nuv.core.env import venv_python, is_venv_valid
from nuv.core.pip_runner import pip_version
from nuv.core.platform_info import platform_name, python_executable
from nuv.core.proxy import resolve_proxy_env
from nuv.core.certs import system_certs_enabled, check_tls
from nuv.core.network import test_url
from nuv.core import logging as log


def _ok(label: str, value: str) -> str:
    return f"  {label:<28} OK, {value}"


def _fail(label: str, value: str) -> str:
    return f"  {label:<28} FAIL, {value}"


def _info(label: str, value: str) -> str:
    return f"  {label:<28} {value}"


def run(cfg: NuvConfig, args) -> int:
    lines: list[str] = []
    failures: list[str] = []

    print("\nnuv doctor\n")

    lines.append(_info("Platform:", platform_name()))

    py_exe = python_executable()
    if py_exe.exists():
        lines.append(_ok("Python:", str(py_exe)))
    else:
        lines.append(_fail("Python:", "not found"))
        failures.append("Python executable not found")

    version = f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
    lines.append(_ok("Python version:", version))

    lines.append(_ok("Project:", str(cfg.project_root)))

    venv_path = cfg.venv_path
    if is_venv_valid(venv_path):
        lines.append(_ok("Venv:", str(venv_path)))
    else:
        lines.append(_info("Venv:", f"not found ({venv_path})"))

    if is_venv_valid(venv_path):
        pip_ver = pip_version(cfg)
        if pip_ver and pip_ver != "unknown":
            pip_ver_short = pip_ver.split()[1] if len(pip_ver.split()) > 1 else pip_ver
            lines.append(_ok("Pip:", pip_ver_short))
        else:
            lines.append(_fail("Pip:", "not available"))
            failures.append("pip not available in venv")
    else:
        lines.append(_info("Pip:", "venv not present"))

    index_url = cfg.index_url or "https://pypi.org/simple (default)"
    lines.append(_info("Index URL:", index_url))

    proxy_env = resolve_proxy_env(cfg.proxy, cfg.no_proxy)
    if proxy_env.get("HTTPS_PROXY"):
        lines.append(_info("Proxy:", f"{cfg.proxy or 'auto'}, {proxy_env['HTTPS_PROXY']}"))
    elif cfg.proxy and cfg.proxy != "auto":
        lines.append(_info("Proxy:", cfg.proxy))
    else:
        lines.append(_info("Proxy:", "none detected"))

    if system_certs_enabled(cfg):
        lines.append(_info("System certificates:", "enabled"))
    else:
        lines.append(_info("System certificates:", "disabled"))

    tls_url = "https://pypi.org"
    tls_result = check_tls(cfg, tls_url)
    if tls_result.ok:
        lines.append(_ok("TLS test:", tls_result.message))
    else:
        lines.append(_fail("TLS test:", tls_result.message))
        failures.append(f"TLS test failed: {tls_result.message}")

    check_index = cfg.index_url or "https://pypi.org"
    index_result = test_url(cfg, check_index)
    if index_result.ok:
        lines.append(_ok("Index connectivity:", index_result.message))
    else:
        lines.append(_fail("Index connectivity:", index_result.message))
        failures.append(f"Index connectivity failed: {index_result.message}")

    for line in lines:
        print(line)

    print()

    if failures:
        print("Issues found:")
        for f in failures:
            print(f"  - {f}")
        print()
        return 1

    print("All checks passed.")
    return 0
