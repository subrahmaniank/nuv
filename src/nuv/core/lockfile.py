"""Lock file management."""

from __future__ import annotations

from pathlib import Path

from nuv.core.config import NuvConfig
from nuv.core.pip_runner import pip_freeze, pip_install_requirements
from nuv.core.command_result import CommandResult
from nuv.core import logging as log


def lock_path(project_root: Path) -> Path:
    return project_root / "requirements.lock"


def write_lock(cfg: NuvConfig) -> None:
    frozen = pip_freeze(cfg)
    path = lock_path(cfg.project_root)
    path.write_text(frozen, encoding="utf-8")
    log.info(f"Lock file written: {path}")


def install_locked(cfg: NuvConfig) -> CommandResult:
    path = lock_path(cfg.project_root)
    if not path.exists():
        from nuv.core.errors import NuvError
        raise NuvError(
            f"Lock file not found: {path}\nRun 'nuv lock' first."
        )
    log.info(f"Installing from lock file: {path}")
    return pip_install_requirements(cfg, path)
