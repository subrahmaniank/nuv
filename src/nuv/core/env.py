"""Virtual environment management."""

from __future__ import annotations

import subprocess
import sys
import venv as _venv
from pathlib import Path

from nuv.core.errors import VenvError
from nuv.core import logging as log
from nuv.core.platform_info import is_windows


def venv_python(venv_path: Path) -> Path:
    if is_windows():
        return venv_path / "Scripts" / "python.exe"
    return venv_path / "bin" / "python"


def venv_scripts_dir(venv_path: Path) -> Path:
    if is_windows():
        return venv_path / "Scripts"
    return venv_path / "bin"


def is_venv_valid(venv_path: Path) -> bool:
    python = venv_python(venv_path)
    return python.exists()


def create_venv(venv_path: Path, python: str | None = None) -> None:
    log.info(f"Creating virtual environment: {venv_path}")

    if python:
        cmd = [python, "-m", "venv", str(venv_path)]
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0:
            raise VenvError(
                f"Failed to create venv with {python}:\n{result.stderr}"
            )
    else:
        try:
            builder = _venv.EnvBuilder(with_pip=False, clear=False, upgrade=False)
            builder.create(str(venv_path))
        except Exception as exc:
            raise VenvError(f"Failed to create venv: {exc}") from exc

    py = venv_python(venv_path)
    result = subprocess.run(
        [str(py), "-m", "ensurepip", "--upgrade"],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        log.warn("ensurepip failed; pip may already be available.")


def ensure_venv(venv_path: Path, python: str | None = None) -> Path:
    if not is_venv_valid(venv_path):
        create_venv(venv_path, python)
    return venv_path
