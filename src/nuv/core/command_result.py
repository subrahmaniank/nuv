"""Command result type."""

from dataclasses import dataclass, field


@dataclass
class CommandResult:
    returncode: int
    stdout: str = ""
    stderr: str = ""
    command: list[str] = field(default_factory=list)

    @property
    def success(self) -> bool:
        return self.returncode == 0

    def __str__(self) -> str:
        parts = [f"returncode={self.returncode}"]
        if self.stdout:
            parts.append(f"stdout={self.stdout!r}")
        if self.stderr:
            parts.append(f"stderr={self.stderr!r}")
        return f"CommandResult({', '.join(parts)})"
