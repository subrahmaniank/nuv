"""nuv venv command."""

from __future__ import annotations

from nuv.core.config import NuvConfig
from nuv.core.env import create_venv, is_venv_valid
from nuv.core import logging as log


def run(cfg: NuvConfig, args) -> int:
    venv_path = cfg.venv_path

    if is_venv_valid(venv_path) and not getattr(args, "force", False):
        log.info(f"Virtual environment already exists: {venv_path}")
        return 0

    create_venv(venv_path, cfg.python)
    log.info("Done")
    return 0
