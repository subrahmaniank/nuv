"""nuv clean command."""

from __future__ import annotations

import shutil

from nuv.core.config import NuvConfig
from nuv.core import logging as log


def run(cfg: NuvConfig, args) -> int:
    venv_path = cfg.venv_path

    if not venv_path.exists():
        log.info(f"Nothing to clean: {venv_path} does not exist.")
        return 0

    log.info(f"Removing: {venv_path}")
    shutil.rmtree(venv_path)
    log.info("Done")
    return 0
