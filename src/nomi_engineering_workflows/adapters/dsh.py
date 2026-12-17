from __future__ import annotations

import json
import os
import shlex
import subprocess
import time
from pathlib import Path
from typing import Any

import jsonschema

from ..snapshot import isolated_env
from .base import AdapterError, AgentRequest, AgentResponse


def _extract_json(text: str) -> dict[str, Any]:
    value = text.strip()
    if value.startswith("```"):
        lines = value.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        value = "\n".join(lines).strip()
    try:
        parsed = json.loads(value)
    except json.JSONDecodeError:
        start = value.find("{")
        end = value.rfind("}")
        if start == -1 or end <= start:
            raise AdapterError("DSH final answer did not contain a JSON object")
        try:
            parsed = json.loads(value[start : end + 1])
        except json.JSONDecodeError as error:
            raise AdapterError(f"DSH final answer was not valid JSON: {error}") from error
    if not isinstance(parsed, dict):
        raise AdapterError("DSH final answer JSON must be an object")
    return parsed


class DshAdapter:
    """Invoke DeepSeek Harness one-shot headless mode.

    The default command is ``dsh``. Override it with ``NOMI_WORKFLOWS_DSH_COMMAND`` as a
    JSON list or shell-like string, or pass ``command=`` explicitly. The adapter
    appends ``--profile headless --json -`` and sends the step prompt on stdin.
    It reads the terminal ``final`` NDJSON event, extracts a JSON object from
    the answer, and validates it against the step's response schema.
    """

    name = "dsh"

    def __init__(self, command: list[str] | str | None = None) -> None:
        if command is None:
            raw = os.environ.get("NOMI_WORKFLOWS_DSH_COMMAND", "dsh").strip()
            if raw.startswith("["):
                loaded = json.loads(raw)
                if not isinstance(loaded, list) or not all(isinstance(x, str) for x in loaded):
                    raise AdapterError("NOMI_WORKFLOWS_DSH_COMMAND JSON must be a list of strings")
                self.command = loaded
            else:
                self.command = shlex.split(raw, posix=(os.name != "nt"))
        elif isinstance(command, str):
            self.command = [command]
        else:
            self.command = list(command)
        if not self.command:
            raise AdapterError("DSH command is empty")

    def invoke(self, request: AgentRequest) -> AgentResponse:
        prompt = request.prompt
        if request.schema is not None:
            prompt += (
                "\n\n## Required structured output\n"
                "Return only one JSON object, without markdown fences or commentary, "
                "that validates against this JSON Schema:\n"
                + json.dumps(request.schema, ensure_ascii=False, indent=2)
                + "\n"
            )
        argv = [*self.command, "--profile", "headless", "--json", "-"]
        started = time.monotonic()
        try:
            completed = subprocess.run(
                argv,
                input=prompt,
                cwd=str(request.cwd),
                env=isolated_env(),
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=request.timeout_seconds,
                check=False,
            )
        except FileNotFoundError as error:
            raise AdapterError(f"DSH command was not found: {self.command[0]}") from error
        except subprocess.TimeoutExpired as error:
            raise AdapterError(f"DSH adapter timed out after {request.timeout_seconds}s") from error

        final: dict[str, Any] | None = None
        for raw_line in completed.stdout.splitlines():
            raw_line = raw_line.strip()
            if not raw_line:
                continue
            try:
                event = json.loads(raw_line)
            except json.JSONDecodeError:
                continue
            if isinstance(event, dict) and event.get("type") == "final":
                final = event

        if completed.returncode != 0 or final is None:
            diagnostic = (completed.stderr or completed.stdout or "").strip()
            if len(diagnostic) > 500:
                diagnostic = diagnostic[-500:]
            raise AdapterError(
                f"DSH headless failed (exit {completed.returncode}, final_event={final is not None}): {diagnostic}"
            )

        reason = final.get("reason")
        if isinstance(reason, dict) and reason.get("kind") not in (None, "completed"):
            raise AdapterError(f"DSH final reason was not completed: {reason}")
        text = final.get("text")
        if not isinstance(text, str) or not text.strip():
            raise AdapterError("DSH final event contained no final text")
        data = _extract_json(text)
        if request.schema is not None:
            try:
                jsonschema.validate(data, request.schema)
            except jsonschema.ValidationError as error:
                raise AdapterError(f"DSH structured output failed schema validation: {error.message}") from error

        usage: dict[str, Any] = {"duration_seconds": round(time.monotonic() - started, 3)}
        if isinstance(final.get("usage"), dict):
            usage["reported"] = final["usage"]
        return AgentResponse(data=data, raw_text=text, usage=usage)
