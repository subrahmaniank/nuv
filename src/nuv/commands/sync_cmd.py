"""nuv sync command."""

from __future__ import annotations

from nuv.core.config import NuvConfig
from nuv.core.env import ensure_venv
from nuv.core.project import get_dependencies
from nuv.core.pip_runner import pip_install
from nuv.core.lockfile import install_locked
from nuv.core import logging as log


def run(cfg: NuvConfig, args) -> int:
    locked = getattr(args, "locked", False)

    ensure_venv(cfg.venv_path, cfg.python)

    if locked:
        log.info("Installing from lock file...")
        install_locked(cfg)
    else:
        deps = get_dependencies(cfg.project_root)
        if not deps:
            log.info("No dependencies found in pyproject.toml.")
        else:
            log.info("Installing dependencies from pyproject.toml...")
            pip_install(cfg, deps)

    log.info("Done")
    return 0
