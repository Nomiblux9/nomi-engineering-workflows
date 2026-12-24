from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Mapping, Protocol

from ..command import CommandError, command_from_env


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


def instrument_command(
    variable: str,
    default: str,
    *,
    command: list[str] | str | None = None,
) -> list[str]:
    """Resolve an instrument command and report invalid overrides as InstrumentError."""
    try:
        return command_from_env(variable, default, command=command)
    except CommandError as exc:
        raise InstrumentError(str(exc)) from exc
