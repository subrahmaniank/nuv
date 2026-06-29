"""nuv pip command - escape hatch to pip."""

from __future__ import annotations

from nuv.core.config import NuvConfig
from nuv.core.env import is_venv_valid
from nuv.core.pip_runner import run_pip
from nuv.core.errors import VenvError
from nuv.core import logging as log


def run(cfg: NuvConfig, args) -> int:
    pip_args: list[str] = args.pip_args
    if not is_venv_valid(cfg.venv_path):
        raise VenvError(
            f"Virtual environment not found: {cfg.venv_path}\nRun 'nuv sync' first."
        )
    result = run_pip(cfg, pip_args)
    return result.returncode
