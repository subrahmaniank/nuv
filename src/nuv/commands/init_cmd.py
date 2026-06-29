"""nuv init command."""

from __future__ import annotations

from pathlib import Path

from nuv.core.config import NuvConfig
from nuv.core.project import create_pyproject
from nuv.core import logging as log


_GITIGNORE_ENTRIES = """\
.venv/
__pycache__/
*.pyc
*.pyo
requirements.lock
.nuv/
"""

_NUV_CONFIG_TEMPLATE = """\
[network]
system-certs = true
proxy = "auto"

[venv]
path = ".venv"
"""


def run(cfg: NuvConfig, args) -> int:
    project_root = cfg.project_root

    pyproject_path = project_root / "pyproject.toml"
    if pyproject_path.exists():
        log.info(f"pyproject.toml already exists: {pyproject_path}")
    else:
        create_pyproject(project_root)
        log.info(f"Created: {pyproject_path}")

    nuv_dir = project_root / ".nuv"
    nuv_dir.mkdir(exist_ok=True)
    nuv_config_path = nuv_dir / "config.toml"
    if not nuv_config_path.exists():
        nuv_config_path.write_text(_NUV_CONFIG_TEMPLATE, encoding="utf-8")
        log.info(f"Created: {nuv_config_path}")
    else:
        log.info(f".nuv/config.toml already exists: {nuv_config_path}")

    gitignore_path = project_root / ".gitignore"
    if not gitignore_path.exists():
        gitignore_path.write_text(_GITIGNORE_ENTRIES, encoding="utf-8")
        log.info(f"Created: {gitignore_path}")
    else:
        existing = gitignore_path.read_text(encoding="utf-8")
        additions = []
        for line in _GITIGNORE_ENTRIES.splitlines():
            if line and line not in existing:
                additions.append(line)
        if additions:
            with open(gitignore_path, "a", encoding="utf-8") as f:
                f.write("\n# nuv\n")
                f.write("\n".join(additions) + "\n")
            log.info(f"Updated: {gitignore_path}")

    log.info("Done")
    return 0
