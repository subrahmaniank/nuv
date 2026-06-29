"""nuv run command."""

from __future__ import annotations

import os
import subprocess

from nuv.core.config import NuvConfig
from nuv.core.env import venv_scripts_dir, is_venv_valid
from nuv.core.network import build_subprocess_env
from nuv.core.errors import VenvError
from nuv.core import logging as log
from nuv.core.platform_info import is_windows


def run(cfg: NuvConfig, args) -> int:
    command: list[str] = args.command
    if not command:
        log.error("No command specified.")
        return 1

    if not is_venv_valid(cfg.venv_path):
        raise VenvError(
            f"Virtual environment not found: {cfg.venv_path}\nRun 'nuv sync' first."
        )

    scripts_dir = venv_scripts_dir(cfg.venv_path)
    env = build_subprocess_env(cfg)
    env["PATH"] = str(scripts_dir) + os.pathsep + env.get("PATH", "")
    env["VIRTUAL_ENV"] = str(cfg.venv_path)

    exe = command[0]
    candidate = scripts_dir / exe
    if is_windows():
        for ext in ("", ".exe", ".cmd", ".bat"):
            if (scripts_dir / (exe + ext)).exists():
                candidate = scripts_dir / (exe + ext)
                break
    else:
        if not candidate.exists():
            candidate = scripts_dir / exe

    resolved_cmd = [str(candidate)] + command[1:] if candidate.exists() else command

    log.verbose(" ".join(str(c) for c in resolved_cmd))

    proc = subprocess.run(resolved_cmd, env=env)
    return proc.returncode
