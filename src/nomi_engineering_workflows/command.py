"""Shared CLI command resolution for adapters and instruments."""
from __future__ import annotations

import json
import os
import shlex
import shutil


class CommandError(RuntimeError):
    """Raised when a configured CLI command override is invalid."""


def command_from_env(
    variable: str,
    default: str,
    *,
    command: list[str] | str | None = None,
    reject_blank_env: bool = False,
) -> list[str]:
    """Resolve a CLI command from an explicit value or an environment variable.

    The environment value may be a JSON list of strings or a shell-like command
    line. The executable is resolved through PATH so Windows npm shims such as
    ``ocr.CMD`` work with ``shell=False``.
    """
    if command is None:
        override = os.environ.get(variable)
        raw = override.strip() if override is not None else ""
        if not raw:
            if reject_blank_env and override is not None:
                raise CommandError(f"{variable} command is empty")
            parts = [default]
        elif raw.startswith("["):
            try:
                loaded = json.loads(raw)
            except json.JSONDecodeError as exc:
                raise CommandError(f"{variable} JSON is invalid: {exc}") from exc
            if not isinstance(loaded, list) or not loaded or not all(isinstance(item, str) and item for item in loaded):
                raise CommandError(f"{variable} JSON must be a non-empty list of strings")
            parts = loaded
        else:
            try:
                parts = shlex.split(raw, posix=(os.name != "nt"))
            except ValueError as exc:
                raise CommandError(f"{variable} command line is invalid: {exc}") from exc
    elif isinstance(command, str):
        parts = [command]
    else:
        parts = list(command)
    if not parts or any(not isinstance(item, str) or not item for item in parts):
        raise CommandError(f"{variable} command is empty or invalid")
    resolved = shutil.which(parts[0])
    if resolved:
        parts[0] = resolved
    return parts
