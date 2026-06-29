# NV Implementation Plan

A detailed implementation plan for building **`nv`**, a corporate-friendly Python environment manager that provides a `uv`-like developer experience while internally using standard Python tooling such as `venv`, `pip`, `pyproject.toml`, system certificates, and corporate proxy support.

---

## 1. Project Goal

Build a cross-platform command-line tool named **`nv`** that works on:

```text
Windows
macOS
Linux
WSL
```

The tool should let developers run:

```bash
nv init
nv sync
nv add requests pandas
nv run python app.py
nv lock
nv doctor
```

Instead of manually using:

```bash
python -m venv .venv
.venv/Scripts/activate
python -m pip install ...
```

On Windows, the final deliverable should support:

```powershell
nv.exe
```

or, for early rollout:

```powershell
nv.cmd
```

On macOS/Linux/WSL, the final deliverable should support:

```bash
nv
```

---

## 2. Core Requirements

### Functional Requirements

`nv` must support these commands:

```text
nv init
nv venv
nv sync
nv add <packages...>
nv remove <packages...>
nv run <command...>
nv pip <pip args...>
nv lock
nv clean
nv doctor
nv config
```

### Network Requirements

`nv` must support corporate environments:

```text
Corporate HTTPS interception
Corporate root CA installed in OS certificate store
Corporate proxy configured at OS level
Corporate PyPI index
Environment proxy variables
```

Required flags:

```bash
--system-certs
--native-tls
--proxy auto
--proxy http://proxy.company.com:8080
--no-proxy localhost,127.0.0.1,.company.com
--index-url https://pypi.company.com/simple
--trusted-host pypi.company.com
```

`--native-tls` should be treated as an alias for `--system-certs`.

### Configuration Requirements

Support configuration from:

```text
1. CLI flags
2. Environment variables
3. Project config
4. User config
5. Corporate/global config
6. Built-in defaults
```

Priority order:

```text
CLI > env vars > project config > user config > global config > defaults
```

---

## 3. Language Choice

Use **Python 3.11+** for the implementation.

Use only the Python standard library for the MVP unless explicitly approved.

Recommended standard-library modules:

```text
argparse
venv
subprocess
pathlib
os
sys
platform
shutil
json
ssl
urllib.request
urllib.error
tomllib
winreg, Windows only
```

Optional dependency for later:

```text
tomli-w
```

Use `tomli-w` only if the organization approves it. Otherwise, implement a small controlled TOML writer for the project’s own sections.

---

## 4. Repository Structure

Create this project structure:

```text
nv/
  pyproject.toml
  README.md
  LICENSE
  src/
    nv/
      __init__.py
      __main__.py
      cli.py
      commands/
        __init__.py
        init_cmd.py
        venv_cmd.py
        sync_cmd.py
        add_cmd.py
        remove_cmd.py
        run_cmd.py
        pip_cmd.py
        lock_cmd.py
        clean_cmd.py
        doctor_cmd.py
        config_cmd.py
      core/
        __init__.py
        config.py
        env.py
        pip_runner.py
        project.py
        lockfile.py
        network.py
        proxy.py
        certs.py
        platform_info.py
        command_result.py
        errors.py
        logging.py
  tests/
    test_config.py
    test_env.py
    test_project.py
    test_proxy.py
    test_pip_runner.py
    test_cli.py
  scripts/
    nv.cmd
    nv
    build_windows.ps1
    build_unix.sh
  examples/
    simple_project/
      pyproject.toml
      app.py
```

---

## 5. `pyproject.toml` for the `nv` Tool Itself

Create this file:

```toml
[project]
name = "nv"
version = "0.1.0"
description = "Corporate-friendly Python environment manager"
requires-python = ">=3.11"
dependencies = []

[project.scripts]
nv = "nv.cli:main"

[build-system]
requires = ["setuptools>=68"]
build-backend = "setuptools.build_meta"
```

For now, avoid third-party dependencies.

---

## 6. Command Behavior Specification

### `nv init`

Purpose:

Create a minimal Python project if none exists.

Command:

```bash
nv init
```

Creates:

```text
pyproject.toml
.nv/config.toml
.gitignore, if missing
```

Example generated `pyproject.toml`:

```toml
[project]
name = "my-project"
version = "0.1.0"
requires-python = ">=3.11"
dependencies = []

[tool.nv]
venv = ".venv"
system-certs = true
proxy = "auto"
```

Example `.gitignore` addition:

```text
.venv/
__pycache__/
*.pyc
requirements.lock
```

Acceptance criteria:

```text
Given an empty directory
When user runs nv init
Then pyproject.toml is created
And .nv/config.toml is created
And command exits 0
```

---

### `nv venv`

Purpose:

Create `.venv`.

Command:

```bash
nv venv
```

Internal behavior:

```bash
python -m venv .venv
```

After creation, ensure pip is available:

```bash
.venv/bin/python -m ensurepip --upgrade
```

Windows equivalent:

```powershell
.venv\Scripts\python.exe -m ensurepip --upgrade
```

Acceptance criteria:

```text
Given a project directory
When user runs nv venv
Then .venv exists
And .venv contains a Python executable
And pip is importable inside .venv
```

---

### `nv sync`

Purpose:

Create/update `.venv` from project dependencies.

Command:

```bash
nv sync
```

Behavior:

```text
1. Load config.
2. Ensure .venv exists.
3. Read dependencies from pyproject.toml [project].dependencies.
4. Install dependencies using pip inside .venv.
5. Respect proxy/certificate/index settings.
```

If `requirements.lock` exists and user passes `--locked`:

```bash
nv sync --locked
```

Then install from lock file:

```bash
python -m pip install -r requirements.lock
```

Acceptance criteria:

```text
Given pyproject.toml has requests
When user runs nv sync
Then requests is installed inside .venv
And global Python environment is not modified
```

---

### `nv add`

Purpose:

Install one or more packages and add them to `pyproject.toml`.

Command:

```bash
nv add requests pandas
```

Behavior:

```text
1. Ensure .venv exists.
2. Install packages using pip.
3. Add package specifiers to [project].dependencies.
4. Avoid duplicate entries.
5. Preserve existing dependencies.
```

Support version specifiers:

```bash
nv add "requests>=2.31" "pandas<3"
```

Acceptance criteria:

```text
Given pyproject.toml exists
When user runs nv add requests
Then requests is installed
And pyproject.toml contains requests in [project].dependencies
```

---

### `nv remove`

Purpose:

Uninstall one or more packages and remove them from `pyproject.toml`.

Command:

```bash
nv remove requests
```

Behavior:

```text
1. Remove matching package from [project].dependencies.
2. Run pip uninstall -y requests.
3. Do not remove transitive dependencies in MVP.
```

Acceptance criteria:

```text
Given requests is in pyproject.toml dependencies
When user runs nv remove requests
Then requests is removed from pyproject.toml
And pip uninstall is executed inside .venv
```

---

### `nv run`

Purpose:

Run a command inside `.venv`.

Command:

```bash
nv run python app.py
nv run pytest
```

Behavior:

```text
1. Ensure .venv exists.
2. Resolve command path inside .venv.
3. Run command with modified PATH so .venv scripts come first.
4. Preserve user environment variables.
5. Inject proxy env vars if configured.
```

Windows behavior:

```text
Use .venv\Scripts
```

macOS/Linux/WSL behavior:

```text
Use .venv/bin
```

Acceptance criteria:

```text
Given .venv exists
When user runs nv run python -c "import sys; print(sys.prefix)"
Then sys.prefix points to .venv
```

---

### `nv pip`

Purpose:

Controlled escape hatch to pip.

Command:

```bash
nv pip list
nv pip install requests
```

Behavior:

Internally run:

```bash
.venv/bin/python -m pip <args>
```

or on Windows:

```powershell
.venv\Scripts\python.exe -m pip <args>
```

Acceptance criteria:

```text
When user runs nv pip list
Then pip list runs inside .venv, not global Python
```

---

### `nv lock`

Purpose:

Generate lock file.

MVP behavior:

```bash
nv lock
```

Internally:

```bash
nv sync
.venv/bin/python -m pip freeze > requirements.lock
```

Windows equivalent:

```powershell
.venv\Scripts\python.exe -m pip freeze > requirements.lock
```

Acceptance criteria:

```text
Given dependencies are installed
When user runs nv lock
Then requirements.lock exists
And contains pinned dependency versions
```

---

### `nv clean`

Purpose:

Delete `.venv`.

Command:

```bash
nv clean
```

Behavior:

```text
Delete configured venv path.
Do not delete source files.
Do not delete pyproject.toml.
```

Acceptance criteria:

```text
Given .venv exists
When user runs nv clean
Then .venv is removed
```

---

### `nv doctor`

Purpose:

Diagnose corporate Python environment.

Command:

```bash
nv doctor
```

Output should check:

```text
OS
Python executable
Python version
Project root
Virtual environment path
Pip availability
Pip version
Corporate index URL
Proxy detection
System certificate mode
TLS test
Index connectivity test
```

Example output:

```text
nv doctor

Platform: Windows 11
Python: OK, C:\Python311\python.exe
Python version: OK, 3.11.8
Project: OK, C:\work\demo
Venv: OK, .venv
Pip: OK, 24.2
Index URL: https://pypi.company.com/simple
Proxy: auto, http://proxy.company.com:8080
System certificates: enabled
TLS test: OK
Index connectivity: OK
```

Acceptance criteria:

```text
When user runs nv doctor
Then command reports status of Python, pip, proxy, certs, and index
And exits 0 if checks pass
And exits non-zero if critical checks fail
```

---

## 7. Configuration Design

### Config Files

Support these paths.

#### Windows global config

```text
C:\ProgramData\nv\config.toml
```

#### Windows user config

```text
%APPDATA%\nv\config.toml
```

#### macOS/Linux/WSL global config

```text
/etc/nv/config.toml
```

#### macOS/Linux/WSL user config

```text
~/.config/nv/config.toml
```

#### Project config

```text
.nv/config.toml
```

and also:

```toml
[tool.nv]
```

inside `pyproject.toml`.

### Config Schema

Use this logical schema:

```toml
[index]
url = "https://pypi.company.com/simple"
extra-url = []
trusted-host = []

[network]
system-certs = true
native-tls = true
proxy = "auto"
no-proxy = "localhost,127.0.0.1,.company.com"
timeout = 60
retries = 3

[venv]
path = ".venv"
python = ""

[pip]
disable-version-check = true
```

### Environment Variables

Support:

```text
NV_INDEX_URL
NV_EXTRA_INDEX_URL
NV_TRUSTED_HOST
NV_SYSTEM_CERTS
NV_NATIVE_TLS
NV_PROXY
NV_NO_PROXY
NV_VENV
NV_PYTHON
NV_TIMEOUT
NV_RETRIES
```

Also respect existing standard proxy variables:

```text
HTTP_PROXY
HTTPS_PROXY
NO_PROXY
http_proxy
https_proxy
no_proxy
```

---

## 8. TLS/System Certificates Implementation

### Goal

Replicate the behavior conceptually similar to:

```bash
uv --system-certs
uv --native-tls
```

In `nv`, both of these should mean:

```text
Use OS/system certificate trust when invoking pip/network operations.
```

### Implementation Behavior

When `system-certs` is enabled, add this to pip install commands:

```bash
--use-feature=truststore
```

Example:

```bash
python -m pip install --use-feature=truststore requests
```

For pip versions where this flag is unnecessary, it should still be acceptable. If pip errors because the flag is unsupported, catch the error and display a helpful message:

```text
Your pip version does not support --use-feature=truststore.
Upgrade pip from the corporate index or disable system-certs.
```

Do **not** implement custom TLS verification logic in `nv`.

---

## 9. Proxy Implementation

### Proxy Priority

Use this order:

```text
1. CLI --proxy
2. NV_PROXY
3. project config
4. user config
5. global config
6. existing HTTP_PROXY / HTTPS_PROXY
7. OS proxy auto-detection
```

### Explicit Proxy

If user passes:

```bash
nv sync --proxy http://proxy.company.com:8080
```

Then set subprocess env:

```text
HTTP_PROXY=http://proxy.company.com:8080
HTTPS_PROXY=http://proxy.company.com:8080
```

### Proxy Auto

If user passes:

```bash
nv sync --proxy auto
```

Then:

```text
Windows: read registry
macOS: use scutil --proxy
Linux/WSL: use environment variables only
```

### Windows Proxy Detection

Implement in `proxy.py`.

Read:

```text
HKCU\Software\Microsoft\Windows\CurrentVersion\Internet Settings
```

Values:

```text
ProxyEnable
ProxyServer
ProxyOverride
```

Handle both formats:

```text
proxy.company.com:8080
```

and:

```text
http=proxy.company.com:8080;https=proxy.company.com:8080
```

Convert to:

```text
HTTP_PROXY=http://proxy.company.com:8080
HTTPS_PROXY=http://proxy.company.com:8080
NO_PROXY=<converted ProxyOverride>
```

### macOS Proxy Detection

Run:

```bash
scutil --proxy
```

Parse fields:

```text
HTTPEnable
HTTPProxy
HTTPPort
HTTPSEnable
HTTPSProxy
HTTPSPort
ExceptionsList
```

Convert to environment variables.

### Linux/WSL Proxy Detection

For MVP, use environment variables only.

Do not attempt PAC file parsing in v1.

---

## 10. Internal Module Design

### `src/nv/cli.py`

Responsibilities:

```text
Create argparse parser
Add global flags
Route to command modules
Return process exit code
```

Global flags:

```text
--project
--venv
--python
--index-url
--extra-index-url
--trusted-host
--system-certs
--native-tls
--proxy
--no-proxy
--verbose
--quiet
```

Pseudo-code:

```python
def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    ctx = AppContext.from_args(args)

    try:
        return args.handler(ctx, args)
    except NvError as exc:
        print_error(exc)
        return exc.exit_code
```

---

### `src/nv/core/env.py`

Responsibilities:

```text
Find Python executable
Create venv
Resolve venv Python path
Resolve venv scripts path
Check whether venv exists
```

Functions:

```python
def venv_python(venv_path: Path) -> Path
def venv_scripts_dir(venv_path: Path) -> Path
def ensure_venv(ctx) -> Path
def create_venv(ctx) -> None
def is_venv_valid(venv_path: Path) -> bool
```

---

### `src/nv/core/pip_runner.py`

Responsibilities:

```text
Build pip command
Apply index URL
Apply proxy env
Apply cert flags
Run pip
Capture errors
```

Functions:

```python
def run_pip(ctx, pip_args: list[str]) -> CommandResult
def pip_install(ctx, packages: list[str]) -> CommandResult
def pip_install_requirements(ctx, requirements_file: Path) -> CommandResult
def pip_uninstall(ctx, packages: list[str]) -> CommandResult
def pip_freeze(ctx) -> str
def pip_version(ctx) -> str
```

All pip commands must use:

```python
[venv_python, "-m", "pip", ...]
```

Never call plain:

```bash
pip
```

---

### `src/nv/core/project.py`

Responsibilities:

```text
Find project root
Read pyproject.toml
Read [project].dependencies
Add dependency
Remove dependency
Read [tool.nv]
```

Functions:

```python
def find_project_root(start: Path) -> Path
def read_pyproject(path: Path) -> dict
def get_dependencies(project_root: Path) -> list[str]
def add_dependencies(project_root: Path, packages: list[str]) -> None
def remove_dependencies(project_root: Path, packages: list[str]) -> None
```

MVP TOML writing approach:

For v1, preserve only controlled format.

If `pyproject.toml` is simple, rewrite the `[project]` section dependencies array.

If file is complex, fail safely:

```text
Could not safely update pyproject.toml automatically.
Install succeeded, but please add this dependency manually:
requests
```

This is better than corrupting the file.

---

### `src/nv/core/config.py`

Responsibilities:

```text
Load config from all levels
Merge config
Apply env vars
Apply CLI overrides
Expose strongly typed config object
```

Create dataclass:

```python
@dataclass
class NvConfig:
    project_root: Path
    venv_path: Path
    python: str | None
    index_url: str | None
    extra_index_urls: list[str]
    trusted_hosts: list[str]
    system_certs: bool
    native_tls: bool
    proxy: str | None
    no_proxy: str | None
    timeout: int
    retries: int
    verbose: bool
```

---

### `src/nv/core/proxy.py`

Responsibilities:

```text
Resolve proxy config
Read OS proxy settings
Convert proxy settings into env vars
```

Functions:

```python
def resolve_proxy_env(ctx) -> dict[str, str]
def get_windows_proxy() -> dict[str, str]
def get_macos_proxy() -> dict[str, str]
def get_linux_proxy() -> dict[str, str]
def normalize_proxy_url(value: str) -> str
```

---

### `src/nv/core/certs.py`

Responsibilities:

```text
Determine whether system certs are enabled
Add pip truststore flag when needed
Perform TLS diagnostic checks
```

Functions:

```python
def system_certs_enabled(ctx) -> bool
def pip_truststore_args(ctx) -> list[str]
def check_tls(ctx) -> CheckResult
```

---

### `src/nv/core/network.py`

Responsibilities:

```text
Build subprocess environment
Apply proxy variables
Apply no_proxy
Connectivity test
```

Functions:

```python
def build_subprocess_env(ctx) -> dict[str, str]
def test_url(ctx, url: str) -> CheckResult
```

Use standard library:

```python
urllib.request
ssl
```

For `nv doctor`, use a short timeout.

---

### `src/nv/core/lockfile.py`

Responsibilities:

```text
Generate requirements.lock
Install from requirements.lock
Check if lock exists
```

Functions:

```python
def lock_path(project_root: Path) -> Path
def write_lock(ctx) -> None
def install_locked(ctx) -> None
```

---

## 11. Subprocess Environment Design

All subprocesses should use a controlled environment.

Pseudo-code:

```python
def build_subprocess_env(ctx):
    env = os.environ.copy()

    proxy_env = resolve_proxy_env(ctx)
    env.update(proxy_env)

    if ctx.config.no_proxy:
        env["NO_PROXY"] = ctx.config.no_proxy
        env["no_proxy"] = ctx.config.no_proxy

    env["PIP_DISABLE_PIP_VERSION_CHECK"] = "1"

    if ctx.config.index_url:
        env["PIP_INDEX_URL"] = ctx.config.index_url

    return env
```

When running `nv run`, prepend `.venv` scripts directory to `PATH`:

```python
env["PATH"] = str(scripts_dir) + os.pathsep + env.get("PATH", "")
```

---

## 12. Error Handling

Create `errors.py`.

```python
class NvError(Exception):
    exit_code = 1

class ProjectNotFoundError(NvError):
    pass

class VenvError(NvError):
    pass

class PipError(NvError):
    pass

class NetworkError(NvError):
    pass

class ConfigError(NvError):
    pass
```

Error messages should be actionable.

Example:

```text
Failed to install packages.

Command:
  .venv\Scripts\python.exe -m pip install --use-feature=truststore requests

Possible causes:
  - Corporate proxy is not configured.
  - Corporate root certificate is missing from the OS trust store.
  - The configured package index is unreachable.

Try:
  nv doctor
  nv sync --proxy auto --system-certs
```

---

## 13. Logging and Verbosity

Default output should be clean.

Example:

```text
Creating virtual environment: .venv
Installing dependencies from pyproject.toml
Done
```

With `--verbose`, show commands:

```text
+ .venv\Scripts\python.exe -m pip install --use-feature=truststore requests
```

With `--quiet`, show only errors.

---

## 14. Testing Plan

Use Python’s built-in `unittest` or `pytest` if allowed.

If avoiding dependencies, use `unittest`.

### Unit Tests

#### `test_env.py`

Test:

```text
venv Python path on Windows
venv Python path on Linux/macOS
scripts dir on Windows
scripts dir on Linux/macOS
```

#### `test_proxy.py`

Test:

```text
normalize proxy.company.com:8080
normalize http=proxy:8080;https=proxy:8080
NO_PROXY conversion
environment proxy priority
```

#### `test_config.py`

Test:

```text
CLI overrides env
env overrides project config
project config overrides user config
defaults work
```

#### `test_project.py`

Test:

```text
read dependencies
add dependency
avoid duplicate dependency
remove dependency
handle missing pyproject.toml
```

#### `test_pip_runner.py`

Test command construction only.

Do not call real pip in unit tests.

Test:

```text
pip command uses venv python
system-certs adds --use-feature=truststore
index-url is added
trusted-host is added
timeout is added
```

### Integration Tests

Create temporary directories.

Test:

```text
nv init
nv venv
nv add requests
nv run python -c "import requests"
nv lock
nv sync --locked
nv clean
```

For corporate network features, mock proxy detection where possible.

---

## 15. Build Strategy

### Stage 1: Script-Based

Start with direct Python execution:

```bash
python -m nv
```

Then:

```bash
pip install -e .
nv --help
```

### Stage 2: Corporate Launcher

#### Windows `scripts/nv.cmd`

```bat
@echo off
python "%~dp0\..\src\nv\__main__.py" %*
```

A better production version points to an installed location:

```bat
@echo off
python "C:\Program Files\nv\nv.py" %*
```

#### macOS/Linux/WSL `scripts/nv`

```bash
#!/usr/bin/env bash
python3 /opt/nv/nv.py "$@"
```

### Stage 3: `nv.exe`

Use PyInstaller only after security approval.

Windows build command:

```powershell
pyinstaller --onefile --name nv src\nv\__main__.py
```

macOS/Linux build command:

```bash
pyinstaller --onefile --name nv src/nv/__main__.py
```

Build each binary on its target platform.

---

## 16. Agentic IDE Implementation Instructions

Paste the following into an agentic IDE.

---

### Agent Prompt

Build a Python 3.11+ CLI project named `nv`.

`nv` is a corporate-friendly Python environment manager. It should provide a `uv`-like command interface but internally use only standard Python mechanisms: `venv`, `pip`, `subprocess`, `pyproject.toml`, and OS/environment proxy settings.

Implement the following repository structure:

```text
nv/
  pyproject.toml
  README.md
  src/
    nv/
      __init__.py
      __main__.py
      cli.py
      commands/
        __init__.py
        init_cmd.py
        venv_cmd.py
        sync_cmd.py
        add_cmd.py
        remove_cmd.py
        run_cmd.py
        pip_cmd.py
        lock_cmd.py
        clean_cmd.py
        doctor_cmd.py
        config_cmd.py
      core/
        __init__.py
        config.py
        env.py
        pip_runner.py
        project.py
        lockfile.py
        network.py
        proxy.py
        certs.py
        platform_info.py
        command_result.py
        errors.py
        logging.py
  tests/
    test_config.py
    test_env.py
    test_project.py
    test_proxy.py
    test_pip_runner.py
  scripts/
    nv.cmd
    nv
```

Implement these commands:

```text
nv init
nv venv
nv sync
nv sync --locked
nv add <packages...>
nv remove <packages...>
nv run <command...>
nv pip <args...>
nv lock
nv clean
nv doctor
nv config get
nv config set
```

Global flags:

```text
--project
--venv
--python
--index-url
--extra-index-url
--trusted-host
--system-certs
--native-tls
--proxy
--no-proxy
--timeout
--retries
--verbose
--quiet
```

Important behavior:

1. Never call plain `pip`.
2. Always call pip as:

```text
<venv_python> -m pip ...
```

3. Use `.venv\Scripts\python.exe` on Windows.
4. Use `.venv/bin/python` on macOS/Linux/WSL.
5. `nv run` must prepend the venv scripts directory to `PATH`.
6. `--native-tls` must be an alias for `--system-certs`.
7. When system certs are enabled, pip install commands should include:

```text
--use-feature=truststore
```

8. Proxy handling:
   - Respect `HTTP_PROXY`, `HTTPS_PROXY`, and `NO_PROXY`.
   - Support `--proxy auto`.
   - On Windows, read proxy from registry:
     `HKCU\Software\Microsoft\Windows\CurrentVersion\Internet Settings`
   - On macOS, run `scutil --proxy`.
   - On Linux/WSL, use environment variables only.
9. Config precedence:
   - CLI
   - environment variables
   - project config
   - user config
   - global config
   - defaults

Use only standard library modules for MVP.

Add unit tests for config merging, venv path resolution, proxy parsing, project dependency updates, and pip command construction.

Do not implement a custom dependency resolver. For `nv lock`, use:

```text
python -m pip freeze > requirements.lock
```

For `nv sync --locked`, use:

```text
python -m pip install -r requirements.lock
```

---

## 17. Suggested Milestone Order for the Agent

Ask the agentic IDE to implement in this order:

### Milestone 1: CLI Skeleton

Files:

```text
src/nv/__main__.py
src/nv/cli.py
src/nv/core/errors.py
src/nv/core/logging.py
```

Goal:

```bash
nv --help
nv init --help
nv sync --help
```

---

### Milestone 2: Config System

Files:

```text
src/nv/core/config.py
```

Implement:

```text
NvConfig dataclass
load_config()
merge_config()
env var overrides
CLI overrides
```

Tests:

```text
tests/test_config.py
```

---

### Milestone 3: Environment Manager

Files:

```text
src/nv/core/env.py
src/nv/commands/venv_cmd.py
```

Implement:

```text
venv path resolution
venv Python path resolution
venv creation
ensurepip
```

Tests:

```text
tests/test_env.py
```

---

### Milestone 4: Project File Handling

Files:

```text
src/nv/core/project.py
src/nv/commands/init_cmd.py
src/nv/commands/add_cmd.py
src/nv/commands/remove_cmd.py
```

Implement:

```text
pyproject.toml creation
dependency reading
dependency adding
dependency removal
```

Tests:

```text
tests/test_project.py
```

---

### Milestone 5: Pip Runner

Files:

```text
src/nv/core/pip_runner.py
src/nv/commands/sync_cmd.py
src/nv/commands/pip_cmd.py
```

Implement:

```text
pip install
pip uninstall
pip freeze
pip version
system-certs pip arg
index-url args
trusted-host args
timeout/retries args
```

Tests:

```text
tests/test_pip_runner.py
```

---

### Milestone 6: `nv run`

Files:

```text
src/nv/commands/run_cmd.py
```

Implement:

```text
run command inside venv
PATH injection
Windows executable resolution
Unix executable resolution
```

Acceptance test:

```bash
nv run python -c "import sys; print(sys.prefix)"
```

---

### Milestone 7: Proxy and Network

Files:

```text
src/nv/core/proxy.py
src/nv/core/network.py
src/nv/core/certs.py
```

Implement:

```text
proxy normalization
env proxy detection
Windows registry proxy detection
macOS scutil proxy detection
Linux env-only proxy
system cert mode
subprocess env builder
```

Tests:

```text
tests/test_proxy.py
```

---

### Milestone 8: Locking

Files:

```text
src/nv/core/lockfile.py
src/nv/commands/lock_cmd.py
```

Implement:

```text
nv lock
nv sync --locked
requirements.lock
```

---

### Milestone 9: Doctor

Files:

```text
src/nv/commands/doctor_cmd.py
src/nv/core/platform_info.py
```

Implement checks:

```text
platform
Python version
venv path
pip version
index URL
proxy detection
system certs mode
TLS/index connectivity
```

---

### Milestone 10: Packaging Scripts

Files:

```text
scripts/nv.cmd
scripts/nv
scripts/build_windows.ps1
scripts/build_unix.sh
README.md
```

Implement:

```text
Windows launcher
Unix launcher
optional PyInstaller build scripts
installation instructions
```

---

## 18. Example Final Usage

After implementation:

```bash
mkdir demo
cd demo

nv init
nv add requests pandas
nv run python -c "import requests, pandas; print('ok')"
nv lock
nv clean
nv sync --locked
nv doctor
```

Corporate usage:

```bash
nv sync \
  --index-url https://pypi.company.com/simple \
  --system-certs \
  --proxy auto
```

Windows:

```powershell
nv sync --index-url https://pypi.company.com/simple --system-certs --proxy auto
```

---

## 19. MVP Definition of Done

The MVP is done when all of this works:

```bash
nv init
nv add requests
nv run python -c "import requests; print(requests.__version__)"
nv lock
nv clean
nv sync --locked
nv doctor
```

And these work on all target platforms:

```text
Windows
macOS
Linux
WSL
```

The tool should not modify the global Python environment.

All package operations must go through the project virtual environment.
