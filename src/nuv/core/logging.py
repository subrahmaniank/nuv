"""Logging and output utilities for nuv."""

import sys


_verbose = False
_quiet = False


def configure(verbose: bool = False, quiet: bool = False) -> None:
    global _verbose, _quiet
    _verbose = verbose
    _quiet = quiet


def info(message: str) -> None:
    if not _quiet:
        print(message)


def verbose(message: str) -> None:
    if _verbose and not _quiet:
        print(f"+ {message}")


def warn(message: str) -> None:
    if not _quiet:
        print(f"Warning: {message}", file=sys.stderr)


def error(message: str) -> None:
    print(f"Error: {message}", file=sys.stderr)


def print_error(exc: Exception) -> None:
    error(str(exc))
