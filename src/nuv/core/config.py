"""Configuration system for nuv.

Priority (highest to lowest):
  CLI flags > environment variables > project config > user config > global config > defaults
"""

from __future__ import annotations

import os
import sys
import tomllib
from dataclasses import dataclass, field
from pathlib import Path


# ---------------------------------------------------------------------------
# Defaults
# ---------------------------------------------------------------------------

DEFAULT_VENV = ".venv"
DEFAULT_TIMEOUT = 60
DEFAULT_RETRIES = 3


# ---------------------------------------------------------------------------
# Platform helpers
# ---------------------------------------------------------------------------

def _global_config_path() -> Path:
    if sys.platform == "win32":
        return Path(r"C:\ProgramData\nuv\config.toml")
    return Path("/etc/nuv/config.toml")


def _user_config_path() -> Path:
    if sys.platform == "win32":
        appdata = os.environ.get("APPDATA", "")
        return Path(appdata) / "nuv" / "config.toml"
    return Path.home() / ".config" / "nuv" / "config.toml"


# ---------------------------------------------------------------------------
# Config dataclass
# ---------------------------------------------------------------------------

@dataclass
class NuvConfig:
    project_root: Path = field(default_factory=Path.cwd)
    venv_path: Path = field(default_factory=lambda: Path(DEFAULT_VENV))
    python: str | None = None
    index_url: str | None = None
    extra_index_urls: list[str] = field(default_factory=list)
    trusted_hosts: list[str] = field(default_factory=list)
    system_certs: bool = False
    native_tls: bool = False
    proxy: str | None = None
    no_proxy: str | None = None
    timeout: int = DEFAULT_TIMEOUT
    retries: int = DEFAULT_RETRIES
    verbose: bool = False
    quiet: bool = False


# ---------------------------------------------------------------------------
# TOML loading helpers
# ---------------------------------------------------------------------------

def _load_toml(path: Path) -> dict:
    if not path.exists():
        return {}
    try:
        with open(path, "rb") as f:
            return tomllib.load(f)
    except Exception:
        return {}


def _extract_nuv_section(data: dict) -> dict:
    """Extract [tool.nuv] or top-level [network]/[index]/[venv]/[pip] sections."""
    result: dict = {}

    # Support [tool.nuv] in pyproject.toml
    tool_nuv = data.get("tool", {}).get("nuv", {})
    result.update(tool_nuv)

    # Support top-level sections in config.toml
    for section in ("index", "network", "venv", "pip"):
        if section in data:
            result.update(data[section])

    return result


# ---------------------------------------------------------------------------
# Merge helpers
# ---------------------------------------------------------------------------

def _apply_toml_section(cfg: NuvConfig, section: dict, project_root: Path | None = None) -> None:
    if "url" in section:
        cfg.index_url = cfg.index_url or section["url"]
    if "index-url" in section:
        cfg.index_url = cfg.index_url or section["index-url"]
    if "extra-url" in section:
        extra = section["extra-url"]
        if isinstance(extra, list):
            cfg.extra_index_urls = cfg.extra_index_urls or extra
    if "trusted-host" in section:
        hosts = section["trusted-host"]
        if isinstance(hosts, list):
            cfg.trusted_hosts = cfg.trusted_hosts or hosts
        elif isinstance(hosts, str):
            cfg.trusted_hosts = cfg.trusted_hosts or [hosts]
    if "system-certs" in section and not cfg.system_certs:
        cfg.system_certs = bool(section["system-certs"])
    if "native-tls" in section and not cfg.native_tls:
        cfg.native_tls = bool(section["native-tls"])
    if "proxy" in section and cfg.proxy is None:
        cfg.proxy = str(section["proxy"])
    if "no-proxy" in section and cfg.no_proxy is None:
        cfg.no_proxy = str(section["no-proxy"])
    if "timeout" in section:
        cfg.timeout = int(section["timeout"])
    if "retries" in section:
        cfg.retries = int(section["retries"])
    if "path" in section and project_root is not None:
        venv_val = section["path"]
        cfg.venv_path = project_root / venv_val
    if "venv" in section and project_root is not None:
        venv_val = section["venv"]
        cfg.venv_path = project_root / venv_val
    if "python" in section and cfg.python is None:
        cfg.python = str(section["python"]) or None


def _apply_env_vars(cfg: NuvConfig) -> None:
    env = os.environ

    if "NUV_INDEX_URL" in env and cfg.index_url is None:
        cfg.index_url = env["NUV_INDEX_URL"]
    if "NUV_EXTRA_INDEX_URL" in env and not cfg.extra_index_urls:
        cfg.extra_index_urls = [u.strip() for u in env["NUV_EXTRA_INDEX_URL"].split(",") if u.strip()]
    if "NUV_TRUSTED_HOST" in env and not cfg.trusted_hosts:
        cfg.trusted_hosts = [h.strip() for h in env["NUV_TRUSTED_HOST"].split(",") if h.strip()]
    if "NUV_SYSTEM_CERTS" in env and not cfg.system_certs:
        cfg.system_certs = env["NUV_SYSTEM_CERTS"].lower() in ("1", "true", "yes")
    if "NUV_NATIVE_TLS" in env and not cfg.native_tls:
        cfg.native_tls = env["NUV_NATIVE_TLS"].lower() in ("1", "true", "yes")
    if "NUV_PROXY" in env and cfg.proxy is None:
        cfg.proxy = env["NUV_PROXY"]
    if "NUV_NO_PROXY" in env and cfg.no_proxy is None:
        cfg.no_proxy = env["NUV_NO_PROXY"]
    if "NUV_VENV" in env:
        cfg.venv_path = cfg.project_root / env["NUV_VENV"]
    if "NUV_PYTHON" in env and cfg.python is None:
        cfg.python = env["NUV_PYTHON"]
    if "NUV_TIMEOUT" in env:
        try:
            cfg.timeout = int(env["NUV_TIMEOUT"])
        except ValueError:
            pass
    if "NUV_RETRIES" in env:
        try:
            cfg.retries = int(env["NUV_RETRIES"])
        except ValueError:
            pass


# ---------------------------------------------------------------------------
# Main loader
# ---------------------------------------------------------------------------

def load_config(
    project_root: Path,
    *,
    cli_index_url: str | None = None,
    cli_extra_index_urls: list[str] | None = None,
    cli_trusted_hosts: list[str] | None = None,
    cli_system_certs: bool | None = None,
    cli_native_tls: bool | None = None,
    cli_proxy: str | None = None,
    cli_no_proxy: str | None = None,
    cli_venv: str | None = None,
    cli_python: str | None = None,
    cli_timeout: int | None = None,
    cli_retries: int | None = None,
    cli_verbose: bool = False,
    cli_quiet: bool = False,
) -> NuvConfig:
    cfg = NuvConfig(project_root=project_root)
    cfg.venv_path = project_root / DEFAULT_VENV

    # --- global config ---
    global_data = _load_toml(_global_config_path())
    _apply_toml_section(cfg, _extract_nuv_section(global_data), project_root)

    # --- user config ---
    user_data = _load_toml(_user_config_path())
    _apply_toml_section(cfg, _extract_nuv_section(user_data), project_root)

    # --- project config: .nuv/config.toml ---
    project_cfg_file = project_root / ".nuv" / "config.toml"
    project_cfg_data = _load_toml(project_cfg_file)
    _apply_toml_section(cfg, _extract_nuv_section(project_cfg_data), project_root)

    # --- project config: [tool.nuv] in pyproject.toml ---
    pyproject_file = project_root / "pyproject.toml"
    pyproject_data = _load_toml(pyproject_file)
    _apply_toml_section(cfg, _extract_nuv_section(pyproject_data), project_root)

    # --- environment variables ---
    _apply_env_vars(cfg)

    # --- CLI overrides (highest priority) ---
    if cli_index_url is not None:
        cfg.index_url = cli_index_url
    if cli_extra_index_urls:
        cfg.extra_index_urls = cli_extra_index_urls
    if cli_trusted_hosts:
        cfg.trusted_hosts = cli_trusted_hosts
    if cli_system_certs is not None:
        cfg.system_certs = cli_system_certs
    if cli_native_tls is not None:
        cfg.native_tls = cli_native_tls
    if cli_proxy is not None:
        cfg.proxy = cli_proxy
    if cli_no_proxy is not None:
        cfg.no_proxy = cli_no_proxy
    if cli_venv is not None:
        cfg.venv_path = project_root / cli_venv
    if cli_python is not None:
        cfg.python = cli_python
    if cli_timeout is not None:
        cfg.timeout = cli_timeout
    if cli_retries is not None:
        cfg.retries = cli_retries

    cfg.verbose = cli_verbose
    cfg.quiet = cli_quiet

    # native_tls is an alias for system_certs
    if cfg.native_tls:
        cfg.system_certs = True

    return cfg
