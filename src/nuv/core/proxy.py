"""Proxy resolution for nuv."""

from __future__ import annotations

import os
import subprocess
import sys


def normalize_proxy_url(value: str) -> str:
    value = value.strip()
    if not value:
        return value
    if "://" not in value:
        return f"http://{value}"
    return value


def _parse_windows_proxy_server(proxy_server: str) -> dict[str, str]:
    result: dict[str, str] = {}

    if "=" in proxy_server:
        for part in proxy_server.split(";"):
            part = part.strip()
            if "=" in part:
                scheme, addr = part.split("=", 1)
                url = normalize_proxy_url(addr)
                if scheme.lower() in ("http", "ftp"):
                    result["HTTP_PROXY"] = url
                elif scheme.lower() == "https":
                    result["HTTPS_PROXY"] = url
        if "HTTP_PROXY" in result and "HTTPS_PROXY" not in result:
            result["HTTPS_PROXY"] = result["HTTP_PROXY"]
        if "HTTPS_PROXY" in result and "HTTP_PROXY" not in result:
            result["HTTP_PROXY"] = result["HTTPS_PROXY"]
    else:
        url = normalize_proxy_url(proxy_server)
        result["HTTP_PROXY"] = url
        result["HTTPS_PROXY"] = url

    return result


def _windows_proxy_override_to_no_proxy(override: str) -> str:
    parts = [p.strip() for p in override.replace(";", ",").split(",") if p.strip()]
    expanded = []
    for p in parts:
        if p.lower() == "<local>":
            expanded.extend(["localhost", "127.0.0.1", "::1"])
        else:
            expanded.append(p)
    return ",".join(expanded)


def get_windows_proxy() -> dict[str, str]:
    if sys.platform != "win32":
        return {}
    try:
        import winreg
        key_path = r"Software\Microsoft\Windows\CurrentVersion\Internet Settings"
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path) as key:
            try:
                proxy_enable, _ = winreg.QueryValueEx(key, "ProxyEnable")
            except FileNotFoundError:
                return {}

            if not proxy_enable:
                return {}

            try:
                proxy_server, _ = winreg.QueryValueEx(key, "ProxyServer")
            except FileNotFoundError:
                return {}

            result = _parse_windows_proxy_server(proxy_server)

            try:
                proxy_override, _ = winreg.QueryValueEx(key, "ProxyOverride")
                if proxy_override:
                    no_proxy = _windows_proxy_override_to_no_proxy(proxy_override)
                    result["NO_PROXY"] = no_proxy
                    result["no_proxy"] = no_proxy
            except FileNotFoundError:
                pass

            return result
    except Exception:
        return {}


def get_macos_proxy() -> dict[str, str]:
    if sys.platform != "darwin":
        return {}
    try:
        proc = subprocess.run(
            ["scutil", "--proxy"],
            capture_output=True,
            text=True,
            timeout=5,
        )
        if proc.returncode != 0:
            return {}

        data: dict[str, str] = {}
        for line in proc.stdout.splitlines():
            line = line.strip()
            if ":" in line:
                k, _, v = line.partition(":")
                data[k.strip()] = v.strip()

        result: dict[str, str] = {}
        exceptions: list[str] = []

        if data.get("HTTPEnable") == "1":
            host = data.get("HTTPProxy", "")
            port = data.get("HTTPPort", "")
            if host:
                url = normalize_proxy_url(f"{host}:{port}" if port else host)
                result["HTTP_PROXY"] = url

        if data.get("HTTPSEnable") == "1":
            host = data.get("HTTPSProxy", "")
            port = data.get("HTTPSPort", "")
            if host:
                url = normalize_proxy_url(f"{host}:{port}" if port else host)
                result["HTTPS_PROXY"] = url

        in_exceptions = False
        for line in proc.stdout.splitlines():
            stripped = line.strip()
            if "ExceptionsList" in stripped:
                in_exceptions = True
                continue
            if in_exceptions:
                if stripped == "}":
                    break
                if ":" in stripped:
                    _, _, val = stripped.partition(":")
                    exceptions.append(val.strip())

        if exceptions:
            no_proxy = ",".join(exceptions)
            result["NO_PROXY"] = no_proxy
            result["no_proxy"] = no_proxy

        return result
    except Exception:
        return {}


def get_linux_proxy() -> dict[str, str]:
    result: dict[str, str] = {}
    env = os.environ
    for key in ("HTTP_PROXY", "http_proxy"):
        if key in env:
            result["HTTP_PROXY"] = normalize_proxy_url(env[key])
            break
    for key in ("HTTPS_PROXY", "https_proxy"):
        if key in env:
            result["HTTPS_PROXY"] = normalize_proxy_url(env[key])
            break
    for key in ("NO_PROXY", "no_proxy"):
        if key in env:
            result["NO_PROXY"] = env[key]
            result["no_proxy"] = env[key]
            break
    return result


def get_os_proxy() -> dict[str, str]:
    if sys.platform == "win32":
        return get_windows_proxy()
    if sys.platform == "darwin":
        return get_macos_proxy()
    return get_linux_proxy()


def resolve_proxy_env(proxy: str | None, no_proxy: str | None) -> dict[str, str]:
    result: dict[str, str] = {}

    if proxy == "auto" or proxy is None:
        os_proxy = get_os_proxy()
        result.update(os_proxy)
        if not result:
            env = os.environ
            for key in ("HTTP_PROXY", "http_proxy"):
                if key in env:
                    result["HTTP_PROXY"] = normalize_proxy_url(env[key])
                    break
            for key in ("HTTPS_PROXY", "https_proxy"):
                if key in env:
                    result["HTTPS_PROXY"] = normalize_proxy_url(env[key])
                    break
    elif proxy:
        url = normalize_proxy_url(proxy)
        result["HTTP_PROXY"] = url
        result["HTTPS_PROXY"] = url

    if no_proxy:
        result["NO_PROXY"] = no_proxy
        result["no_proxy"] = no_proxy

    return result
