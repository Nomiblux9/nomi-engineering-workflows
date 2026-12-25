from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Protocol

from ..command import CommandError, command_from_env


class AdapterError(RuntimeError):
    """Raised when an agent adapter cannot obtain a valid structured result."""


def adapter_command(
    variable: str,
    default: str,
    *,
    command: list[str] | str | None = None,
    reject_blank_env: bool = False,
) -> list[str]:
    """Resolve an adapter command and report invalid overrides as AdapterError."""
    try:
        return command_from_env(variable, default, command=command, reject_blank_env=reject_blank_env)
    except CommandError as exc:
        raise AdapterError(str(exc)) from exc


@dataclass(frozen=True)
class AgentRequest:
    step_id: str
    prompt: str
    schema: dict[str, Any] | None
    cwd: Path
    run_dir: Path
    timeout_seconds: int = 900


@dataclass
class AgentResponse:
    data: dict[str, Any]
    raw_text: str
    usage: dict[str, Any] = field(default_factory=dict)


class AgentAdapter(Protocol):
    name: str

    def invoke(self, request: AgentRequest) -> AgentResponse:
        """Execute one semantic agent step and return schema-validated JSON data."""
        ...
