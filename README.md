# nv

**Corporate-friendly Python environment manager.**

`nv` gives developers a clean, `uv`-like command-line experience for managing Python virtual environments and dependencies — while internally relying only on standard Python tooling (`venv`, `pip`, `pyproject.toml`, `subprocess`). No Rust binaries, no third-party runtime dependencies, no surprises on corporate machines.

---

## Why nv Exists

Modern Python tooling like `uv` and `poetry` is excellent in open environments, but it regularly breaks down inside corporate networks because of:

- **HTTPS interception** — corporate firewalls replace TLS certificates with their own root CA, causing SSL verification failures in tools that bundle their own certificate store.
- **Private package indexes** — packages must be fetched from an internal PyPI mirror, not the public internet.
- **Authenticated proxies** — outbound HTTP/HTTPS traffic is routed through a corporate proxy that many tools do not detect automatically.
- **Locked-down machines** — installing Rust-compiled binaries or third-party wheels requires security approval and often a lengthy procurement process.

`nv` solves this by:

1. Using **only Python's standard library** — no third-party packages to install or approve.
2. Delegating all network operations to **`pip`**, which already understands corporate proxy and certificate conventions.
3. Reading the **OS proxy and certificate store** natively on Windows (registry), macOS (`scutil`), and Linux (environment variables).
4. Exposing every corporate concern as a first-class flag (`--system-certs`, `--proxy auto`, `--index-url`, `--trusted-host`).
5. Shipping as a plain Python script, a `.cmd` launcher, or an optional single-file `.exe` — all without requiring anything beyond Python 3.11.

---

## Prerequisites

| Requirement | Version | Notes |
|---|---|---|
| Python | 3.11 or later | Must be on `PATH` |
| pip | Any modern version | Bundled with Python; `nv` manages it inside `.venv` |
| OS | Windows, macOS, Linux, WSL | All supported |

No third-party Python packages are required to run `nv`. The only optional dependency is **PyInstaller**, needed only when building a standalone `.exe` / binary (see [Building a Standalone Binary](#building-a-standalone-binary)).

---

## Installation

### Option 1 — Editable install (recommended for development)

```bash
git clone <repo-url>
cd nv
pip install -e .
nv --help
```

### Option 2 — Run directly without installing

```bash
# Windows
python src\nv\__main__.py --help

# macOS / Linux / WSL
python3 src/nv/__main__.py --help
```

### Option 3 — Shell launcher scripts

**Windows** (`scripts\nv.cmd`) — add `scripts\` to your `PATH` or copy `nv.cmd` to a directory already on `PATH`:

```powershell
scripts\nv.cmd --help
```

**macOS / Linux / WSL** (`scripts/nv`) — make executable and add to `PATH`:

```bash
chmod +x scripts/nv
scripts/nv --help
```

### Option 4 — Standalone binary (requires PyInstaller approval)

See [Building a Standalone Binary](#building-a-standalone-binary).

---

## Quick Start

```bash
mkdir demo
cd demo

nv init                          # create pyproject.toml and .nv/config.toml
nv add requests pandas           # install and register dependencies
nv run python -c "import requests, pandas; print('ok')"
nv lock                          # pin all versions to requirements.lock
nv clean                         # delete .venv
nv sync --locked                 # reinstall from requirements.lock
nv doctor                        # diagnose proxy, certs, and connectivity
```

---

## Commands

### `nv init`

Initialize a new project in the current directory.

Creates:
- `pyproject.toml` — minimal project manifest with `[project]` and `[tool.nv]` sections.
- `.nv/config.toml` — project-level `nv` configuration.
- `.gitignore` — adds `.venv/`, `__pycache__/`, `*.pyc`, `requirements.lock` if the file does not already exist.

```bash
nv init
```

---

### `nv venv`

Create the virtual environment at the configured path (default: `.venv`).

```bash
nv venv
nv venv --force        # recreate even if .venv already exists
```

Internally runs `python -m venv .venv` followed by `ensurepip --upgrade` to guarantee pip is available.

---

### `nv sync`

Create the virtual environment (if absent) and install all dependencies listed in `[project].dependencies` inside `pyproject.toml`.

```bash
nv sync                # install from pyproject.toml
nv sync --locked       # install from requirements.lock instead
```

The global Python environment is never modified.

---

### `nv add`

Install one or more packages into `.venv` and append them to `[project].dependencies` in `pyproject.toml`. Duplicate entries are skipped.

```bash
nv add requests
nv add "requests>=2.31" "pandas<3"
```

---

### `nv remove`

Uninstall one or more packages from `.venv` and remove them from `[project].dependencies`.

```bash
nv remove requests
nv remove requests pandas
```

Transitive dependencies are not removed automatically in the current version.

---

### `nv run`

Run any command inside the virtual environment. The `.venv` scripts directory is prepended to `PATH` so tools like `pytest`, `black`, and `mypy` resolve to the venv-installed versions automatically.

```bash
nv run python app.py
nv run pytest
nv run python -c "import sys; print(sys.prefix)"
```

---

### `nv pip`

Escape hatch: run any `pip` subcommand directly inside the virtual environment. Pip is always invoked as `<venv_python> -m pip`, never as a global `pip`.

```bash
nv pip list
nv pip show requests
nv pip install --upgrade pip
```

---

### `nv lock`

Sync dependencies and generate a `requirements.lock` file with fully pinned versions using `pip freeze`.

```bash
nv lock
```

The lock file can then be used with `nv sync --locked` for reproducible installs.

---

### `nv clean`

Delete the virtual environment directory. Source files and `pyproject.toml` are never touched.

```bash
nv clean
```

---

### `nv doctor`

Diagnose the Python environment, virtual environment, pip, proxy settings, TLS configuration, and package index connectivity. Useful for troubleshooting corporate network issues.

```bash
nv doctor
```

Example output:

```
nv doctor

  Platform:                    Windows 11
  Python:                      OK, C:\Python311\python.exe
  Python version:              OK, 3.11.8
  Project:                     OK, C:\work\demo
  Venv:                        OK, .venv
  Pip:                         OK, 24.2
  Index URL:                   https://pypi.company.com/simple
  Proxy:                       auto, http://proxy.company.com:8080
  System certificates:         enabled
  TLS test:                    OK
  Index connectivity:          OK

All checks passed.
```

Exits `0` when all checks pass, non-zero when any critical check fails.

---

### `nv config`

Show the resolved configuration or read/write individual values in `.nv/config.toml`.

```bash
nv config                        # print all resolved config values
nv config get proxy              # print a single value
nv config set proxy auto         # write a value to .nv/config.toml
nv config set index-url https://pypi.company.com/simple
```

---

## Global Flags

All flags can be placed before the subcommand. They override environment variables and config files.

| Flag | Argument | Default | Description |
|---|---|---|---|
| `--project` | `DIR` | cwd | Project root directory. `nv` searches upward for `pyproject.toml` from the current directory by default. |
| `--venv` | `PATH` | `.venv` | Path to the virtual environment, relative to the project root. |
| `--python` | `PATH` | system Python | Python executable used to create the virtual environment. |
| `--index-url` | `URL` | PyPI | Primary package index URL. Passed as `--index-url` to pip. |
| `--extra-index-url` | `URL` | — | Additional package index URL. Can be repeated. Passed as `--extra-index-url` to pip. |
| `--trusted-host` | `HOST` | — | Mark a hostname as trusted (skips SSL verification for that host). Can be repeated. |
| `--system-certs` | flag | `false` | Use the operating system's certificate trust store instead of pip's bundled certificates. Adds `--use-feature=truststore` to all pip invocations. Required when the corporate firewall performs HTTPS interception. |
| `--native-tls` | flag | `false` | Alias for `--system-certs`. |
| `--proxy` | `URL\|auto` | — | Proxy URL (e.g. `http://proxy.company.com:8080`) or `auto` to detect from the OS. On Windows, reads `HKCU\Software\Microsoft\Windows\CurrentVersion\Internet Settings`. On macOS, runs `scutil --proxy`. On Linux/WSL, reads `HTTP_PROXY`/`HTTPS_PROXY` environment variables. |
| `--no-proxy` | `HOSTS` | — | Comma-separated list of hostnames or patterns that bypass the proxy (e.g. `localhost,127.0.0.1,.company.com`). |
| `--timeout` | `SECS` | `60` | Network timeout in seconds for pip operations. |
| `--retries` | `N` | `3` | Number of retries for failed network requests in pip operations. |
| `--verbose`, `-v` | flag | `false` | Show the full pip command being executed before running it. |
| `--quiet`, `-q` | flag | `false` | Suppress all output except errors. |

### Command-specific flags

| Command | Flag | Description |
|---|---|---|
| `nv venv` | `--force` | Recreate the virtual environment even if it already exists. |
| `nv sync` | `--locked` | Install from `requirements.lock` instead of `pyproject.toml`. |

---

## Configuration

`nv` merges configuration from six layers. The layer listed first wins:

| Priority | Source |
|---|---|
| 1 | CLI flags |
| 2 | `NV_*` environment variables |
| 3 | Project config: `.nv/config.toml` or `[tool.nv]` in `pyproject.toml` |
| 4 | User config: `~/.config/nv/config.toml` (macOS/Linux) or `%APPDATA%\nv\config.toml` (Windows) |
| 5 | Global config: `/etc/nv/config.toml` (macOS/Linux) or `C:\ProgramData\nv\config.toml` (Windows) |
| 6 | Built-in defaults |

### Config file schema

```toml
# .nv/config.toml  (or [tool.nv] section in pyproject.toml)

[index]
url = "https://pypi.company.com/simple"
extra-url = []
trusted-host = ["pypi.company.com"]

[network]
system-certs = true
native-tls = true          # alias for system-certs
proxy = "auto"
no-proxy = "localhost,127.0.0.1,.company.com"
timeout = 60
retries = 3

[venv]
path = ".venv"
python = ""                # leave empty to use the system default
```

The same keys are also valid inside `[tool.nv]` in `pyproject.toml`:

```toml
[tool.nv]
venv = ".venv"
system-certs = true
proxy = "auto"
```

### Environment variables

| Variable | Equivalent flag | Description |
|---|---|---|
| `NV_INDEX_URL` | `--index-url` | Primary package index URL |
| `NV_EXTRA_INDEX_URL` | `--extra-index-url` | Comma-separated extra index URLs |
| `NV_TRUSTED_HOST` | `--trusted-host` | Comma-separated trusted hostnames |
| `NV_SYSTEM_CERTS` | `--system-certs` | Set to `true` or `1` to enable |
| `NV_NATIVE_TLS` | `--native-tls` | Alias for `NV_SYSTEM_CERTS` |
| `NV_PROXY` | `--proxy` | Proxy URL or `auto` |
| `NV_NO_PROXY` | `--no-proxy` | Comma-separated no-proxy hosts |
| `NV_VENV` | `--venv` | Virtual environment path |
| `NV_PYTHON` | `--python` | Python executable path |
| `NV_TIMEOUT` | `--timeout` | Network timeout in seconds |
| `NV_RETRIES` | `--retries` | Network retry count |

Standard proxy variables `HTTP_PROXY`, `HTTPS_PROXY`, `NO_PROXY` (and their lowercase equivalents) are also honoured and passed through to pip subprocess calls.

---

## Corporate Usage Examples

### Private PyPI mirror with HTTPS interception

```bash
nv sync \
  --index-url https://pypi.company.com/simple \
  --trusted-host pypi.company.com \
  --system-certs \
  --proxy auto
```

### Authenticated proxy with no-proxy bypass

```bash
nv add requests \
  --proxy http://proxy.company.com:8080 \
  --no-proxy "localhost,127.0.0.1,.company.com"
```

### Persistent corporate settings via project config

Create `.nv/config.toml` in the repository root:

```toml
[index]
url = "https://pypi.company.com/simple"
trusted-host = ["pypi.company.com"]

[network]
system-certs = true
proxy = "auto"
no-proxy = "localhost,127.0.0.1,.company.com"
```

All `nv` commands in the project will pick this up automatically with no flags needed.

### Diagnose a broken environment

```bash
nv doctor
```

---

## Project Structure

```
nv/
├── pyproject.toml                  # package metadata and build config
├── README.md
├── src/
│   └── nv/
│       ├── __init__.py
│       ├── __main__.py             # entry point for python -m nv
│       ├── cli.py                  # argparse parser, flag definitions, subcommand routing
│       ├── commands/
│       │   ├── __init__.py
│       │   ├── init_cmd.py         # nv init
│       │   ├── venv_cmd.py         # nv venv
│       │   ├── sync_cmd.py         # nv sync
│       │   ├── add_cmd.py          # nv add
│       │   ├── remove_cmd.py       # nv remove
│       │   ├── run_cmd.py          # nv run
│       │   ├── pip_cmd.py          # nv pip
│       │   ├── lock_cmd.py         # nv lock
│       │   ├── clean_cmd.py        # nv clean
│       │   ├── doctor_cmd.py       # nv doctor
│       │   └── config_cmd.py       # nv config
│       └── core/
│           ├── __init__.py
│           ├── config.py           # NvConfig dataclass + 6-level config loader
│           ├── env.py              # venv creation, Python path resolution (Win/Unix)
│           ├── pip_runner.py       # all pip calls via <venv_python> -m pip
│           ├── project.py          # pyproject.toml read/write (dependency management)
│           ├── lockfile.py         # requirements.lock generation and install
│           ├── network.py          # subprocess env builder + connectivity tests
│           ├── proxy.py            # Windows registry, macOS scutil, Linux env proxy
│           ├── certs.py            # --use-feature=truststore integration
│           ├── platform_info.py    # OS and Python version detection
│           ├── command_result.py   # subprocess result dataclass
│           ├── errors.py           # typed exception hierarchy
│           └── logging.py          # info / verbose / warn / error output helpers
├── tests/
│   ├── test_cli.py                 # CLI parser and flag tests
│   ├── test_config.py              # config merging and priority tests
│   ├── test_env.py                 # venv path resolution tests
│   ├── test_project.py             # pyproject.toml read/write tests
│   ├── test_pip_runner.py          # pip command construction tests
│   └── test_proxy.py               # proxy parsing and resolution tests
├── scripts/
│   ├── nv.cmd                      # Windows shell launcher
│   ├── nv                          # Unix shell launcher
│   ├── build_windows.ps1           # PyInstaller build script for Windows
│   └── build_unix.sh               # PyInstaller build script for macOS/Linux
└── examples/
    └── simple_project/
        ├── pyproject.toml
        └── app.py
```

---

## Building a Standalone Binary

A standalone binary bundles Python and `nv` into a single executable. This is useful for distributing `nv` to machines that may not have the right Python version, or for avoiding the need to run `pip install` on managed machines.

> **Requires security approval.** PyInstaller is a third-party tool. Obtain organisational approval before using it in a corporate environment.

### Windows — `nv.exe`

```powershell
# From the repo root
.\scripts\build_windows.ps1
# Output: dist\nv.exe
```

Or manually:

```powershell
pip install pyinstaller
pyinstaller --onefile --name nv src\nv\__main__.py
```

### macOS / Linux / WSL — `nv`

```bash
# From the repo root
./scripts/build_unix.sh
# Output: dist/nv
```

Or manually:

```bash
pip install pyinstaller
pyinstaller --onefile --name nv src/nv/__main__.py
```

Build each binary on its target platform — cross-compilation is not supported by PyInstaller.

---

## Running Tests

`nv` uses Python's built-in `unittest` module. No test dependencies need to be installed.

```bash
# Discover and run all tests
python -m unittest discover tests/ -v

# Run a specific test module
python -m unittest tests.test_config -v
python -m unittest tests.test_proxy -v
```

If `pytest` is available in your environment:

```bash
pytest tests/ -v
```

The test suite covers:

| File | What is tested |
|---|---|
| `test_cli.py` | Argument parsing for all subcommands and global flags |
| `test_config.py` | 6-level config priority, env var overrides, TOML loading |
| `test_env.py` | Venv Python path resolution on Windows and Unix |
| `test_project.py` | Dependency read, add, remove, duplicate prevention, TOML rewriting |
| `test_pip_runner.py` | Pip command construction: index args, cert args, timeout, never plain `pip` |
| `test_proxy.py` | Proxy URL normalisation, Windows registry parsing, OS proxy detection |

---

## Design Decisions

**Standard library only.** Every import in `nv` resolves to the Python standard library. This means `nv` can be dropped onto any Python 3.11+ machine without a prior `pip install` step — critical in corporate environments where internet access may be restricted before the tool is configured.

**pip as the network layer.** Rather than making raw HTTPS requests, `nv` delegates all package operations to pip. This means `nv` inherits pip's battle-tested handling of proxies, certificates, retries, and index authentication without reimplementing any of it.

**Venv-isolated pip.** All pip invocations use `<venv>/Scripts/python.exe -m pip` (Windows) or `<venv>/bin/python -m pip` (Unix). Plain `pip` is never called, preventing accidental modification of the global Python environment.

**OS-native proxy detection.** `--proxy auto` reads from the Windows registry (`HKCU\...\Internet Settings`), macOS `scutil --proxy`, or Linux environment variables, matching the behaviour that browsers and corporate tools use on each platform.

**`--system-certs` / `--native-tls`.** When enabled, `--use-feature=truststore` is appended to every pip install command. This tells pip to use the OS certificate store, making it work correctly behind corporate HTTPS inspection proxies without needing to manually export and configure certificate bundles.

**TOML writing without dependencies.** `nv` reads TOML using the standard-library `tomllib` module (Python 3.11+). For writing, it uses a targeted regex-based rewriter that modifies only the `[project].dependencies` array, leaving the rest of the file untouched. If the file is too complex to rewrite safely, `nv` reports the problem and asks the user to update manually rather than silently corrupting the file.
