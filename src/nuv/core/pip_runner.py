"""Pip runner - all pip operations go through venv python."""

from __future__ import annotations

import subprocess
from pathlib import Path

from nuv.core.command_result import CommandResult
from nuv.core.config import NuvConfig
from nuv.core.env import venv_python
from nuv.core.errors import PipError
from nuv.core.network import build_subprocess_env
from nuv.core import logging as log


def _build_pip_base(cfg: NuvConfig) -> list[str]:
    py = venv_python(cfg.venv_path)
    return [str(py), "-m", "pip"]


def _build_index_args(cfg: NuvConfig) -> list[str]:
    args: list[str] = []
    if cfg.index_url:
        args += ["--index-url", cfg.index_url]
    for url in cfg.extra_index_urls:
        args += ["--extra-index-url", url]
    for host in cfg.trusted_hosts:
        args += ["--trusted-host", host]
    return args


def _build_network_args(cfg: NuvConfig) -> list[str]:
    args: list[str] = []
    if cfg.timeout:
        args += ["--timeout", str(cfg.timeout)]
    if cfg.retries:
        args += ["--retries", str(cfg.retries)]
    return args


def _build_cert_args(cfg: NuvConfig) -> list[str]:
    from nuv.core.certs import pip_truststore_args
    return pip_truststore_args(cfg)


def _run(cmd: list[str], cfg: NuvConfig, capture: bool = True) -> CommandResult:
    env = build_subprocess_env(cfg)
    log.verbose(" ".join(cmd))
    if capture:
        proc = subprocess.run(cmd, capture_output=True, text=True, env=env)
    else:
        proc = subprocess.run(cmd, env=env)
        return CommandResult(returncode=proc.returncode, command=cmd)
    return CommandResult(
        returncode=proc.returncode,
        stdout=proc.stdout,
        stderr=proc.stderr,
        command=cmd,
    )


def run_pip(cfg: NuvConfig, pip_args: list[str]) -> CommandResult:
    cmd = _build_pip_base(cfg) + pip_args
    return _run(cmd, cfg, capture=False)


def pip_install(cfg: NuvConfig, packages: list[str]) -> CommandResult:
    cmd = (
        _build_pip_base(cfg)
        + ["install"]
        + _build_cert_args(cfg)
        + _build_index_args(cfg)
        + _build_network_args(cfg)
        + packages
    )
    result = _run(cmd, cfg, capture=True)
    if not result.success:
        _raise_pip_error(result)
    return result


def pip_install_requirements(cfg: NuvConfig, requirements_file: Path) -> CommandResult:
    cmd = (
        _build_pip_base(cfg)
        + ["install"]
        + _build_cert_args(cfg)
        + _build_index_args(cfg)
        + _build_network_args(cfg)
        + ["-r", str(requirements_file)]
    )
    result = _run(cmd, cfg, capture=True)
    if not result.success:
        _raise_pip_error(result)
    return result


def pip_uninstall(cfg: NuvConfig, packages: list[str]) -> CommandResult:
    cmd = _build_pip_base(cfg) + ["uninstall", "-y"] + packages
    result = _run(cmd, cfg, capture=True)
    if not result.success:
        _raise_pip_error(result)
    return result


def pip_freeze(cfg: NuvConfig) -> str:
    cmd = _build_pip_base(cfg) + ["freeze"]
    result = _run(cmd, cfg, capture=True)
    if not result.success:
        _raise_pip_error(result)
    return result.stdout


def pip_version(cfg: NuvConfig) -> str:
    cmd = _build_pip_base(cfg) + ["--version"]
    result = _run(cmd, cfg, capture=True)
    if not result.success:
        return "unknown"
    return result.stdout.strip()


def _raise_pip_error(result: CommandResult) -> None:
    cmd_str = " ".join(result.command)
    stderr = result.stderr.strip()

    truststore_hint = ""
    if "truststore" in stderr.lower() or "use-feature" in stderr.lower():
        truststore_hint = (
            "\nYour pip version does not support --use-feature=truststore.\n"
            "Upgrade pip from the corporate index or disable system-certs."
        )

    raise PipError(
        f"Failed to run pip.\n\n"
        f"Command:\n  {cmd_str}\n\n"
        f"Output:\n{stderr}{truststore_hint}\n\n"
        f"Possible causes:\n"
        f"  - Corporate proxy is not configured.\n"
        f"  - Corporate root certificate is missing from the OS trust store.\n"
        f"  - The configured package index is unreachable.\n\n"
        f"Try:\n  nuv doctor\n  nuv sync --proxy auto --system-certs"
    )
