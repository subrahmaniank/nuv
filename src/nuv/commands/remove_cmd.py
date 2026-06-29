"""nuv remove command."""

from __future__ import annotations

from nuv.core.config import NuvConfig
from nuv.core.env import is_venv_valid
from nuv.core.project import remove_dependencies
from nuv.core.pip_runner import pip_uninstall
from nuv.core import logging as log
from nuv.core.errors import VenvError


def run(cfg: NuvConfig, args) -> int:
    packages: list[str] = args.packages
    if not packages:
        log.error("No packages specified.")
        return 1

    if not is_venv_valid(cfg.venv_path):
        raise VenvError(
            f"Virtual environment not found: {cfg.venv_path}\nRun 'nuv venv' or 'nuv sync' first."
        )

    remove_dependencies(cfg.project_root, packages)
    log.info(f"Removed from pyproject.toml: {', '.join(packages)}")

    pip_uninstall(cfg, packages)
    log.info("Done")
    return 0
