"""Platform detection utilities."""

import os
import platform
import sys
from pathlib import Path


def is_windows() -> bool:
    return sys.platform == "win32"


def is_wsl() -> bool:
    if sys.platform != "linux":
        return False
    try:
        with open("/proc/version", "r") as f:
            return "microsoft" in f.read().lower()
    except OSError:
        return False


def is_macos() -> bool:
    return sys.platform == "darwin"


def is_linux() -> bool:
    return sys.platform == "linux" and not is_wsl()


def platform_name() -> str:
    if is_windows():
        win_ver = platform.win32_ver()
        release = win_ver[0] if win_ver[0] else platform.release()
        return f"Windows {release}"
    if is_wsl():
        return f"WSL ({platform.release()})"
    if is_macos():
        return f"macOS {platform.mac_ver()[0]}"
    return f"Linux {platform.release()}"


def python_executable() -> Path:
    return Path(sys.executable)
