"""Main CLI for nuv - corporate-friendly Python environment manager."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from nuv.core.config import load_config
from nuv.core.errors import NuvError, ProjectNotFoundError
from nuv.core import logging as log
from nuv.core.project import find_project_root


def build_parser() -> argparse.ArgumentParser:
    from nuv import __version__

    parser = argparse.ArgumentParser(
        prog="nuv",
        description=(
            "nuv - Corporate-friendly Python environment manager\n"
            "\n"
            "Manages Python virtual environments and dependencies using standard\n"
            "tooling (venv, pip, pyproject.toml) with full support for corporate\n"
            "proxies, private package indexes, and OS certificate stores."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "commands:\n"
            "  init                Initialize a new project (pyproject.toml, .nuv/config.toml)\n"
            "  venv                Create the virtual environment (.venv)\n"
            "  sync                Install dependencies from pyproject.toml\n"
            "  sync --locked       Install from requirements.lock\n"
            "  add <pkg...>        Install packages and add to pyproject.toml\n"
            "  remove <pkg...>     Uninstall packages and remove from pyproject.toml\n"
            "  run <cmd...>        Run a command inside the virtual environment\n"
            "  pip <args...>       Run pip directly inside the virtual environment\n"
            "  lock                Generate requirements.lock (pip freeze)\n"
            "  clean               Delete the virtual environment\n"
            "  doctor              Diagnose proxy, certs, pip, and connectivity\n"
            "  config              Show resolved configuration\n"
            "  config get <key>    Print a single config value\n"
            "  config set <k> <v>  Write a value to .nuv/config.toml\n"
            "\n"
            "examples:\n"
            "  nuv init\n"
            "  nuv add requests pandas\n"
            "  nuv run python app.py\n"
            "  nuv sync --index-url https://pypi.company.com/simple --system-certs --proxy auto\n"
            "  nuv doctor\n"
        ),
    )

    parser.add_argument(
        "--version", "-V",
        action="version",
        version=f"nuv {__version__}",
        help="Show version and exit",
    )

    # Global flags
    parser.add_argument(
        "--project", metavar="DIR",
        help="Project root directory (default: nearest parent containing pyproject.toml)",
    )
    parser.add_argument(
        "--venv", metavar="PATH",
        help="Virtual environment path relative to project root (default: .venv)",
    )
    parser.add_argument(
        "--python", metavar="PATH",
        help="Python executable used to create the virtual environment",
    )
    parser.add_argument(
        "--index-url", metavar="URL",
        help="Primary package index URL (passed as --index-url to pip)",
    )
    parser.add_argument(
        "--extra-index-url",
        metavar="URL",
        action="append",
        dest="extra_index_urls",
        default=[],
        help="Additional package index URL, can be repeated (--extra-index-url to pip)",
    )
    parser.add_argument(
        "--trusted-host",
        metavar="HOST",
        action="append",
        dest="trusted_hosts",
        default=[],
        help="Mark hostname as trusted, skipping SSL verification for it (can be repeated)",
    )
    parser.add_argument(
        "--system-certs",
        action="store_true",
        default=None,
        help="Use OS certificate store for TLS; adds --use-feature=truststore to pip",
    )
    parser.add_argument(
        "--native-tls",
        action="store_true",
        default=None,
        help="Alias for --system-certs",
    )
    parser.add_argument(
        "--proxy", metavar="URL|auto",
        help="Proxy URL (e.g. http://proxy:8080) or 'auto' to detect from OS",
    )
    parser.add_argument(
        "--no-proxy", metavar="HOSTS",
        help="Comma-separated hostnames that bypass the proxy (e.g. localhost,.company.com)",
    )
    parser.add_argument(
        "--timeout", type=int, metavar="SECS",
        help="Network timeout in seconds for pip operations (default: 60)",
    )
    parser.add_argument(
        "--retries", type=int, metavar="N",
        help="Number of retries for failed pip network requests (default: 3)",
    )
    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="Show pip commands as they are executed",
    )
    parser.add_argument(
        "-q", "--quiet",
        action="store_true",
        help="Suppress all output except errors",
    )

    subparsers = parser.add_subparsers(dest="command", metavar="COMMAND")

    # init
    p_init = subparsers.add_parser("init", help="Initialize a new project")
    p_init.set_defaults(handler=_handle_init)

    # venv
    p_venv = subparsers.add_parser("venv", help="Create virtual environment")
    p_venv.add_argument("--force", action="store_true", help="Recreate if exists")
    p_venv.set_defaults(handler=_handle_venv)

    # sync
    p_sync = subparsers.add_parser("sync", help="Sync dependencies")
    p_sync.add_argument("--locked", action="store_true", help="Install from lock file")
    p_sync.set_defaults(handler=_handle_sync)

    # add
    p_add = subparsers.add_parser("add", help="Add and install packages")
    p_add.add_argument("packages", nargs="+", metavar="PACKAGE")
    p_add.set_defaults(handler=_handle_add)

    # remove
    p_remove = subparsers.add_parser("remove", help="Remove and uninstall packages")
    p_remove.add_argument("packages", nargs="+", metavar="PACKAGE")
    p_remove.set_defaults(handler=_handle_remove)

    # run
    p_run = subparsers.add_parser("run", help="Run a command inside the venv")
    p_run.add_argument("command", nargs=argparse.REMAINDER, metavar="CMD")
    p_run.set_defaults(handler=_handle_run)

    # pip
    p_pip = subparsers.add_parser("pip", help="Run pip inside the venv")
    p_pip.add_argument("pip_args", nargs=argparse.REMAINDER, metavar="ARGS")
    p_pip.set_defaults(handler=_handle_pip)

    # lock
    p_lock = subparsers.add_parser("lock", help="Generate requirements.lock")
    p_lock.set_defaults(handler=_handle_lock)

    # clean
    p_clean = subparsers.add_parser("clean", help="Remove virtual environment")
    p_clean.set_defaults(handler=_handle_clean)

    # doctor
    p_doctor = subparsers.add_parser("doctor", help="Diagnose environment")
    p_doctor.set_defaults(handler=_handle_doctor)

    # config
    p_config = subparsers.add_parser("config", help="Show or modify configuration")
    config_sub = p_config.add_subparsers(dest="config_subcommand")
    p_config.set_defaults(handler=_handle_config)

    p_config_get = config_sub.add_parser("get", help="Get a config value")
    p_config_get.add_argument("key", nargs="?", help="Config key")

    p_config_set = config_sub.add_parser("set", help="Set a config value")
    p_config_set.add_argument("key", help="Config key")
    p_config_set.add_argument("value", help="Config value")

    return parser


def _resolve_project_root(args) -> Path:
    if args.project:
        return Path(args.project).resolve()
    try:
        return find_project_root()
    except ProjectNotFoundError:
        return Path.cwd()


def _build_config(args):
    project_root = _resolve_project_root(args)

    system_certs = None
    if getattr(args, "system_certs", None):
        system_certs = True
    native_tls = None
    if getattr(args, "native_tls", None):
        native_tls = True

    cfg = load_config(
        project_root,
        cli_index_url=getattr(args, "index_url", None),
        cli_extra_index_urls=getattr(args, "extra_index_urls", None) or None,
        cli_trusted_hosts=getattr(args, "trusted_hosts", None) or None,
        cli_system_certs=system_certs,
        cli_native_tls=native_tls,
        cli_proxy=getattr(args, "proxy", None),
        cli_no_proxy=getattr(args, "no_proxy", None),
        cli_venv=getattr(args, "venv", None),
        cli_python=getattr(args, "python", None),
        cli_timeout=getattr(args, "timeout", None),
        cli_retries=getattr(args, "retries", None),
        cli_verbose=getattr(args, "verbose", False),
        cli_quiet=getattr(args, "quiet", False),
    )
    return cfg


# --- handlers ---

def _handle_init(cfg, args) -> int:
    from nuv.commands import init_cmd
    return init_cmd.run(cfg, args)


def _handle_venv(cfg, args) -> int:
    from nuv.commands import venv_cmd
    return venv_cmd.run(cfg, args)


def _handle_sync(cfg, args) -> int:
    from nuv.commands import sync_cmd
    return sync_cmd.run(cfg, args)


def _handle_add(cfg, args) -> int:
    from nuv.commands import add_cmd
    return add_cmd.run(cfg, args)


def _handle_remove(cfg, args) -> int:
    from nuv.commands import remove_cmd
    return remove_cmd.run(cfg, args)


def _handle_run(cfg, args) -> int:
    from nuv.commands import run_cmd
    return run_cmd.run(cfg, args)


def _handle_pip(cfg, args) -> int:
    from nuv.commands import pip_cmd
    return pip_cmd.run(cfg, args)


def _handle_lock(cfg, args) -> int:
    from nuv.commands import lock_cmd
    return lock_cmd.run(cfg, args)


def _handle_clean(cfg, args) -> int:
    from nuv.commands import clean_cmd
    return clean_cmd.run(cfg, args)


def _handle_doctor(cfg, args) -> int:
    from nuv.commands import doctor_cmd
    return doctor_cmd.run(cfg, args)


def _handle_config(cfg, args) -> int:
    from nuv.commands import config_cmd
    return config_cmd.run(cfg, args)


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    log.configure(
        verbose=getattr(args, "verbose", False),
        quiet=getattr(args, "quiet", False),
    )

    if not args.command:
        parser.print_help()
        return 0

    cfg = _build_config(args)

    handler = getattr(args, "handler", None)
    if handler is None:
        parser.print_help()
        return 0

    try:
        return handler(cfg, args)
    except NuvError as exc:
        log.print_error(exc)
        return exc.exit_code
    except KeyboardInterrupt:
        return 130
