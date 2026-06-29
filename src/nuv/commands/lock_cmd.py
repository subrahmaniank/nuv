"""nuv lock command."""

from __future__ import annotations

from nuv.core.config import NuvConfig
from nuv.core.env import ensure_venv
from nuv.core.project import get_dependencies
from nuv.core.pip_runner import pip_install
from nuv.core.lockfile import write_lock
from nuv.core import logging as log


def run(cfg: NuvConfig, args) -> int:
    ensure_venv(cfg.venv_path, cfg.python)

    deps = get_dependencies(cfg.project_root)
    if deps:
        log.info("Syncing dependencies before locking...")
        pip_install(cfg, deps)

    log.info("Generating lock file...")
    write_lock(cfg)
    log.info("Done")
    return 0
