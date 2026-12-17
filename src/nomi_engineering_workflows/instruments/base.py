from __future__ import annotations

import json
import os
import shlex
import shutil
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Mapping, Protocol


class InstrumentError(RuntimeError):
    """Raised when an advisory review instrument cannot produce a usable result."""

    def __init__(self, message: str, metadata: dict[str, Any] | None = None) -> None:
        super().__init__(message)
        self.metadata = dict(metadata or {})


@dataclass(frozen=True)
class InstrumentRequest:
    step_id: str
    repo: Path
    run_dir: Path
    scope: Mapping[str, Any]
    timeout_seconds: int = 1800


@dataclass
class InstrumentResponse:
    findings: list[dict[str, Any]]
    metadata: dict[str, Any] = field(default_factory=dict)


class AdvisoryInstrument(Protocol):
    name: str

    def review(self, request: InstrumentRequest) -> InstrumentResponse:
        """Run one optional advisory review and return normalized findings."""
        ...


def command_from_env(
    variable: str,
    default: str,
    *,
    command: list[str] | str | None = None,
) -> list[str]:
    """Resolve an instrument command from an explicit value or an environment variable.

    The environment value may be a JSON list of strings or a shell-like command
    line, matching NOMI_WORKFLOWS_DSH_COMMAND. The executable is resolved through
    PATH so Windows npm shims such as ``ocr.CMD`` work with ``shell=False``.
    """
    if command is None:
        raw = os.environ.get(variable, "").strip()
        if not raw:
            parts = [default]
        elif raw.startswith("["):
            try:
                loaded = json.loads(raw)
            except json.JSONDecodeError as exc:
                raise InstrumentError(f"{variable} JSON is invalid: {exc}") from exc
            if not isinstance(loaded, list) or not loaded or not all(isinstance(item, str) and item for item in loaded):
                raise InstrumentError(f"{variable} JSON must be a non-empty list of strings")
            parts = loaded
        else:
            parts = shlex.split(raw, posix=(os.name != "nt"))
    elif isinstance(command, str):
        parts = [command]
    else:
        parts = list(command)
    if not parts or any(not isinstance(item, str) or not item for item in parts):
        raise InstrumentError(f"{variable} command is empty or invalid")
    resolved = shutil.which(parts[0])
    if resolved:
        parts[0] = resolved
    return parts
