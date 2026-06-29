"""Project file (pyproject.toml) handling."""

from __future__ import annotations

import re
import tomllib
from pathlib import Path

from nuv.core.errors import ProjectNotFoundError


def find_project_root(start: Path | None = None) -> Path:
    current = (start or Path.cwd()).resolve()
    for directory in [current, *current.parents]:
        if (directory / "pyproject.toml").exists():
            return directory
    raise ProjectNotFoundError(
        f"No pyproject.toml found in {start or Path.cwd()} or any parent directory.\n"
        "Run 'nuv init' to create a new project."
    )


def read_pyproject(path: Path) -> dict:
    if not path.exists():
        return {}
    with open(path, "rb") as f:
        return tomllib.load(f)


def get_dependencies(project_root: Path) -> list[str]:
    data = read_pyproject(project_root / "pyproject.toml")
    return list(data.get("project", {}).get("dependencies", []))


def _pkg_name(spec: str) -> str:
    return re.split(r"[><=!;@\s\[]", spec)[0].strip().lower()


def add_dependencies(project_root: Path, packages: list[str]) -> None:
    pyproject_path = project_root / "pyproject.toml"
    current = get_dependencies(project_root)
    current_names = {_pkg_name(d) for d in current}

    to_add = [p for p in packages if _pkg_name(p) not in current_names]
    if not to_add:
        return

    updated = current + to_add
    _rewrite_dependencies(pyproject_path, updated)


def remove_dependencies(project_root: Path, packages: list[str]) -> None:
    pyproject_path = project_root / "pyproject.toml"
    current = get_dependencies(project_root)
    remove_names = {_pkg_name(p) for p in packages}
    updated = [d for d in current if _pkg_name(d) not in remove_names]
    _rewrite_dependencies(pyproject_path, updated)


def _rewrite_dependencies(pyproject_path: Path, dependencies: list[str]) -> None:
    if not pyproject_path.exists():
        raise ProjectNotFoundError(f"pyproject.toml not found at {pyproject_path}")

    content = pyproject_path.read_text(encoding="utf-8")

    if dependencies:
        dep_lines = "\n".join(f'    "{d}",' for d in dependencies)
        new_block = f"[\n{dep_lines}\n]"
    else:
        new_block = "[]"

    pattern_inline = r'(?m)(^dependencies\s*=\s*)\[\s*\]'
    if re.search(pattern_inline, content):
        new_content = re.sub(pattern_inline, f"dependencies = {new_block}", content)
        pyproject_path.write_text(new_content, encoding="utf-8")
        return

    pattern_multi = r'(?ms)(^dependencies\s*=\s*\[)(.*?)(\])'
    match = re.search(pattern_multi, content)
    if match:
        new_content = (
            content[: match.start()]
            + f"dependencies = {new_block}"
            + content[match.end() :]
        )
        pyproject_path.write_text(new_content, encoding="utf-8")
        return

    project_header = re.search(r'(?m)^\[project\]', content)
    if project_header:
        insert_pos = project_header.end()
        new_content = (
            content[: insert_pos]
            + f"\ndependencies = {new_block}\n"
            + content[insert_pos :]
        )
        pyproject_path.write_text(new_content, encoding="utf-8")
        return

    raise RuntimeError(
        "Could not safely update pyproject.toml automatically.\n"
        "Please update [project].dependencies manually."
    )


def create_pyproject(project_root: Path, name: str | None = None) -> None:
    project_name = name or project_root.name
    pyproject_path = project_root / "pyproject.toml"
    content = f"""\
[project]
name = "{project_name}"
version = "0.1.0"
requires-python = ">=3.11"
dependencies = []

[tool.nuv]
venv = ".venv"
system-certs = true
proxy = "auto"
"""
    pyproject_path.write_text(content, encoding="utf-8")
