# nuv

**Corporate-friendly Python environment manager.**

`nuv` gives developers a clean, `uv`-like command-line experience for managing Python virtual environments and dependencies — while internally relying only on standard Python tooling (`venv`, `pip`, `pyproject.toml`, `subprocess`). No Rust binaries, no third-party runtime dependencies, no surprises on corporate machines.

---

## Why nuv Exists

Modern Python tooling like `uv` and `poetry` is excellent in open environments, but it regularly breaks down inside corporate networks because of:

- **HTTPS interception** — corporate firewalls replace TLS certificates with their own root CA, causing SSL verification failures in tools that bundle their own certificate store.
- **Private package indexes** — packages must be fetched from an internal PyPI mirror, not the public internet.
- **Authenticated proxies** — outbound HTTP/HTTPS traffic is routed through a corporate proxy that many tools do not detect automatically.
- **Locked-down machines** — installing Rust-compiled binaries or third-party wheels requires security approval and often a lengthy procurement process.

`nuv` solves this by:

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
| pip | Any modern version | Bundled with Python; `nuv` manages it inside `.venv` |
| OS | Windows, macOS, Linux, WSL | All supported |

No third-party Python packages are required to run `nuv`. The only optional dependency is **PyInstaller**, needed only when building a standalone `.exe` / binary (see [Building a Standalone Binary](#building-a-standalone-binary)).

---

## Installation

### Option 1 — Editable install (recommended for development)

```bash
git clone <repo-url>
cd nuv
pip install -e .
nuv --help
```

### Option 2 — Run directly without installing

```bash
# Windows
python src\nuv\__main__.py --help

# macOS / Linux / WSL
python3 src/nuv/__main__.py --help
```

### Option 3 — Shell launcher scripts

**Windows** (`scripts\nuv.cmd`) — add `scripts\` to your `PATH` or copy `nuv.cmd` to a directory already on `PATH`:

```powershell
scripts\nuv.cmd --help
```

**macOS / Linux / WSL** (`scripts/nuv`) — make executable and add to `PATH`:

```bash
chmod +x scripts/nuv
scripts/nuv --help
```

### Option 4 — Standalone binary (requires PyInstaller approval)

See [Building a Standalone Binary](#building-a-standalone-binary).

---

## Quick Start

```bash
mkdir demo
cd demo

nuv init                          # create pyproject.toml and .nuv/config.toml
nuv add requests pandas           # install and register dependencies
nuv run python -c "import requests, pandas; print('ok')"
nuv lock                          # pin all versions to requirements.lock
nuv clean                         # delete .venv
nuv sync --locked                 # reinstall from requirements.lock
nuv doctor                        # diagnose proxy, certs, and connectivity
```

---

## Commands

### `nuv init`

Initialize a new project in the current directory.

Creates:
- `pyproject.toml` — minimal project manifest with `[project]` and `[tool.nuv]` sections.
- `.nuv/config.toml` — project-level `nuv` configuration.
- `.gitignore` — adds `.venv/`, `__pycache__/`, `*.pyc`, `requirements.lock` if the file does not already exist.

```bash
nuv init
```

---

### `nuv venv`

Create the virtual environment at the configured path (default: `.venv`).

```bash
nuv venv
nuv venv --force        # recreate even if .venv already exists
```

Internally runs `python -m venv .venv` followed by `ensurepip --upgrade` to guarantee pip is available.

---

### `nuv sync`

Create the virtual environment (if absent) and install all dependencies listed in `[project].dependencies` inside `pyproject.toml`.

```bash
nuv sync                # install from pyproject.toml
nuv sync --locked       # install from requirements.lock instead
```

The global Python environment is never modified.

---

### `nuv add`

Install one or more packages into `.venv` and append them to `[project].dependencies` in `pyproject.toml`. Duplicate entries are skipped.

```bash
nuv add requests
nuv add "requests>=2.31" "pandas<3"
```

---

### `nuv remove`

Uninstall one or more packages from `.venv` and remove them from `[project].dependencies`.

```bash
nuv remove requests
nuv remove requests pandas
```

Transitive dependencies are not removed automatically in the current version.

---

### `nuv run`

Run any command inside the virtual environment. The `.venv` scripts directory is prepended to `PATH` so tools like `pytest`, `black`, and `mypy` resolve to the venv-installed versions automatically.

```bash
nuv run python app.py
nuv run pytest
nuv run python -c "import sys; print(sys.prefix)"
```

---

### `nuv pip`

Escape hatch: run any `pip` subcommand directly inside the virtual environment. Pip is always invoked as `<venv_python> -m pip`, never as a global `pip`.

```bash
nuv pip list
nuv pip show requests
nuv pip install --upgrade pip
```

---

### `nuv lock`

Sync dependencies and generate a `requirements.lock` file with fully pinned versions using `pip freeze`.

```bash
nuv lock
```

The lock file can then be used with `nuv sync --locked` for reproducible installs.

---

### `nuv clean`

Delete the virtual environment directory. Source files and `pyproject.toml` are never touched.

```bash
nuv clean
```

---

### `nuv doctor`

Diagnose the Python environment, virtual environment, pip, proxy settings, TLS configuration, and package index connectivity. Useful for troubleshooting corporate network issues.

```bash
nuv doctor
```

Example output:

```
nuv doctor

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

### `nuv config`

Show the resolved configuration or read/write individual values in `.nuv/config.toml`.

```bash
nuv config                        # print all resolved config values
nuv config get proxy              # print a single value
nuv config set proxy auto         # write a value to .nuv/config.toml
nuv config set index-url https://pypi.company.com/simple
```

---

## Global Flags

All flags can be placed before the subcommand. They override environment variables and config files.

| Flag | Argument | Default | Description |
|---|---|---|---|
| `--project` | `DIR` | cwd | Project root directory. `nuv` searches upward for `pyproject.toml` from the current directory by default. |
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
| `nuv venv` | `--force` | Recreate the virtual environment even if it already exists. |
| `nuv sync` | `--locked` | Install from `requirements.lock` instead of `pyproject.toml`. |

---

## Configuration

`nuv` merges configuration from six layers. The layer listed first wins:

| Priority | Source |
|---|---|
| 1 | CLI flags |
| 2 | `NV_*` environment variables |
| 3 | Project config: `.nuv/config.toml` or `[tool.nuv]` in `pyproject.toml` |
| 4 | User config: `~/.config/nuv/config.toml` (macOS/Linux) or `%APPDATA%\nuv\config.toml` (Windows) |
| 5 | Global config: `/etc/nuv/config.toml` (macOS/Linux) or `C:\ProgramData\nuv\config.toml` (Windows) |
| 6 | Built-in defaults |

### Config file schema

```toml
# .nuv/config.toml  (or [tool.nuv] section in pyproject.toml)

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

The same keys are also valid inside `[tool.nuv]` in `pyproject.toml`:

```toml
[tool.nuv]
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
nuv sync \
  --index-url https://pypi.company.com/simple \
  --trusted-host pypi.company.com \
  --system-certs \
  --proxy auto
```

### Authenticated proxy with no-proxy bypass

```bash
nuv add requests \
  --proxy http://proxy.company.com:8080 \
  --no-proxy "localhost,127.0.0.1,.company.com"
```

### Persistent corporate settings via project config

Create `.nuv/config.toml` in the repository root:

```toml
[index]
url = "https://pypi.company.com/simple"
trusted-host = ["pypi.company.com"]

[network]
system-certs = true
proxy = "auto"
no-proxy = "localhost,127.0.0.1,.company.com"
```

All `nuv` commands in the project will pick this up automatically with no flags needed.

### Diagnose a broken environment

```bash
nuv doctor
```

---

## Project Structure

```
nuv/
├── pyproject.toml                  # package metadata and build config
├── README.md
├── src/
│   └── nuv/
│       ├── __init__.py
│       ├── __main__.py             # entry point for python -m nuv
│       ├── cli.py                  # argparse parser, flag definitions, subcommand routing
│       ├── commands/
│       │   ├── __init__.py
│       │   ├── init_cmd.py         # nuv init
│       │   ├── venv_cmd.py         # nuv venv
│       │   ├── sync_cmd.py         # nuv sync
│       │   ├── add_cmd.py          # nuv add
│       │   ├── remove_cmd.py       # nuv remove
│       │   ├── run_cmd.py          # nuv run
│       │   ├── pip_cmd.py          # nuv pip
│       │   ├── lock_cmd.py         # nuv lock
│       │   ├── clean_cmd.py        # nuv clean
│       │   ├── doctor_cmd.py       # nuv doctor
│       │   └── config_cmd.py       # nuv config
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
│   ├── nuv.cmd                      # Windows shell launcher
│   ├── nuv                          # Unix shell launcher
│   ├── build_windows.ps1           # PyInstaller build script for Windows
│   └── build_unix.sh               # PyInstaller build script for macOS/Linux
└── examples/
    └── simple_project/
        ├── pyproject.toml
        └── app.py
```

---

## Building a Standalone Binary

A standalone binary bundles Python and `nuv` into a single executable. This is useful for distributing `nuv` to machines that may not have the right Python version, or for avoiding the need to run `pip install` on managed machines.

> **Requires security approval.** PyInstaller is a third-party tool. Obtain organisational approval before using it in a corporate environment.

### Windows — `nuv.exe`

```powershell
# From the repo root
.\scripts\build_windows.ps1
# Output: dist\nuv.exe
```

Or manually:

```powershell
pip install pyinstaller
pyinstaller --onefile --name nuv src\nuv\__main__.py
```

### macOS / Linux / WSL — `nuv`

```bash
# From the repo root
./scripts/build_unix.sh
# Output: dist/nuv
```

Or manually:

```bash
pip install pyinstaller
pyinstaller --onefile --name nuv src/nuv/__main__.py
```

Build each binary on its target platform — cross-compilation is not supported by PyInstaller.

---

## Running Tests

`nuv` uses Python's built-in `unittest` module. No test dependencies need to be installed.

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

**Standard library only.** Every import in `nuv` resolves to the Python standard library. This means `nuv` can be dropped onto any Python 3.11+ machine without a prior `pip install` step — critical in corporate environments where internet access may be restricted before the tool is configured.

**pip as the network layer.** Rather than making raw HTTPS requests, `nuv` delegates all package operations to pip. This means `nuv` inherits pip's battle-tested handling of proxies, certificates, retries, and index authentication without reimplementing any of it.

**Venv-isolated pip.** All pip invocations use `<venv>/Scripts/python.exe -m pip` (Windows) or `<venv>/bin/python -m pip` (Unix). Plain `pip` is never called, preventing accidental modification of the global Python environment.

**OS-native proxy detection.** `--proxy auto` reads from the Windows registry (`HKCU\...\Internet Settings`), macOS `scutil --proxy`, or Linux environment variables, matching the behaviour that browsers and corporate tools use on each platform.

**`--system-certs` / `--native-tls`.** When enabled, `--use-feature=truststore` is appended to every pip install command. This tells pip to use the OS certificate store, making it work correctly behind corporate HTTPS inspection proxies without needing to manually export and configure certificate bundles.

**TOML writing without dependencies.** `nuv` reads TOML using the standard-library `tomllib` module (Python 3.11+). For writing, it uses a targeted regex-based rewriter that modifies only the `[project].dependencies` array, leaving the rest of the file untouched. If the file is too complex to rewrite safely, `nuv` reports the problem and asks the user to update manually rather than silently corrupting the file.
