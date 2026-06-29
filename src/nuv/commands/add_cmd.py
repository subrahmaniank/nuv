"""nuv add command."""

from __future__ import annotations

from nuv.core.config import NuvConfig
from nuv.core.env import ensure_venv
from nuv.core.project import add_dependencies
from nuv.core.pip_runner import pip_install
from nuv.core import logging as log


def run(cfg: NuvConfig, args) -> int:
    packages: list[str] = args.packages
    if not packages:
        log.error("No packages specified.")
        return 1

    ensure_venv(cfg.venv_path, cfg.python)

    log.info(f"Installing: {' '.join(packages)}")
    pip_install(cfg, packages)

    add_dependencies(cfg.project_root, packages)
    log.info(f"Added to pyproject.toml: {', '.join(packages)}")
    log.info("Done")
    return 0
