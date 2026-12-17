from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Protocol


class AdapterError(RuntimeError):
    """Raised when an agent adapter cannot obtain a valid structured result."""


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
