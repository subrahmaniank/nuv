"""nuv config command."""

from __future__ import annotations

import tomllib
from pathlib import Path

from nuv.core.config import NuvConfig
from nuv.core import logging as log


def run(cfg: NuvConfig, args) -> int:
    subcommand = getattr(args, "config_subcommand", None)

    if subcommand == "get":
        return _config_get(cfg, args)
    elif subcommand == "set":
        return _config_set(cfg, args)
    else:
        _print_config(cfg)
        return 0


def _print_config(cfg: NuvConfig) -> None:
    print("Current configuration:")
    print(f"  project_root:      {cfg.project_root}")
    print(f"  venv_path:         {cfg.venv_path}")
    print(f"  python:            {cfg.python or '(default)'}")
    print(f"  index_url:         {cfg.index_url or '(default)'}")
    print(f"  extra_index_urls:  {cfg.extra_index_urls or []}")
    print(f"  trusted_hosts:     {cfg.trusted_hosts or []}")
    print(f"  system_certs:      {cfg.system_certs}")
    print(f"  proxy:             {cfg.proxy or '(none)'}")
    print(f"  no_proxy:          {cfg.no_proxy or '(none)'}")
    print(f"  timeout:           {cfg.timeout}")
    print(f"  retries:           {cfg.retries}")


def _config_get(cfg: NuvConfig, args) -> int:
    key = getattr(args, "key", None)
    if not key:
        _print_config(cfg)
        return 0

    val = getattr(cfg, key.replace("-", "_"), None)
    if val is None:
        log.error(f"Unknown config key: {key}")
        return 1
    print(val)
    return 0


def _config_set(cfg: NuvConfig, args) -> int:
    key = getattr(args, "key", None)
    value = getattr(args, "value", None)

    if not key or value is None:
        log.error("Usage: nuv config set <key> <value>")
        return 1

    config_path = cfg.project_root / ".nuv" / "config.toml"
    config_path.parent.mkdir(exist_ok=True)

    existing: dict = {}
    if config_path.exists():
        with open(config_path, "rb") as f:
            existing = tomllib.load(f)

    section_map = {
        "index-url": ("index", "url"),
        "system-certs": ("network", "system-certs"),
        "proxy": ("network", "proxy"),
        "no-proxy": ("network", "no-proxy"),
        "venv": ("venv", "path"),
        "python": ("venv", "python"),
        "timeout": ("network", "timeout"),
        "retries": ("network", "retries"),
    }

    if key in section_map:
        section, field = section_map[key]
        if section not in existing:
            existing[section] = {}
        existing[section][field] = value
    else:
        existing[key] = value

    _write_toml(config_path, existing)
    log.info(f"Set {key} = {value} in {config_path}")
    return 0


def _write_toml(path: Path, data: dict) -> None:
    lines: list[str] = []
    top_level: dict = {}
    sections: dict = {}

    for k, v in data.items():
        if isinstance(v, dict):
            sections[k] = v
        else:
            top_level[k] = v

    for k, v in top_level.items():
        lines.append(f"{k} = {_toml_value(v)}")

    for section, fields in sections.items():
        if lines:
            lines.append("")
        lines.append(f"[{section}]")
        for k, v in fields.items():
            lines.append(f"{k} = {_toml_value(v)}")

    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _toml_value(v) -> str:
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (int, float)):
        return str(v)
    if isinstance(v, list):
        items = ", ".join(_toml_value(i) for i in v)
        return f"[{items}]"
    return f'"{v}"'
