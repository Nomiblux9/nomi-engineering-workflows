from __future__ import annotations

import json
import subprocess
import time
from typing import Any

import jsonschema

from ..instruments.base import InstrumentError, command_from_env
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
            raise AdapterError("Claude Code final answer did not contain a JSON object")
        try:
            parsed = json.loads(value[start : end + 1])
        except json.JSONDecodeError as error:
            raise AdapterError(f"Claude Code final answer was not valid JSON: {error}") from error
    if not isinstance(parsed, dict):
        raise AdapterError("Claude Code final answer JSON must be an object")
    return parsed


def _parse_envelope(stdout: str) -> dict[str, Any] | None:
    raw = stdout.strip()
    if not raw:
        return None
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError:
        for line in reversed(raw.splitlines()):
            line = line.strip()
            if not line.startswith("{"):
                continue
            try:
                parsed = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(parsed, dict) and parsed.get("type") == "result":
                return parsed
        return None
    return parsed if isinstance(parsed, dict) else None


def _diagnostic(stderr: str, stdout: str, limit: int = 500) -> str:
    parts = []
    if (stderr or "").strip():
        parts.append(stderr.strip()[-limit:])
    if (stdout or "").strip():
        parts.append(stdout.strip()[-limit:])
    return " | ".join(parts)


class ClaudeAdapter:
    """Invoke Claude Code in non-interactive print mode for a semantic step.

    The default command is ``claude``. Override it with
    ``NOMI_WORKFLOWS_CLAUDE_COMMAND`` as a JSON list or shell-like string, or
    pass ``command=`` explicitly. Claude receives the prompt on stdin and is
    restricted to read-only built-in tools plus a small allow-list of read-only
    git subcommands. The adapter requests a single JSON result envelope, extracts
    the structured answer, validates it against the step schema, and records
    reported usage when present.
    """

    name = "claude"
    _ALLOWED_TOOLS = "Read,Grep,Glob,Bash(git diff:*),Bash(git status:*),Bash(git log:*),Bash(git show:*),Bash(git rev-parse:*),Bash(git ls-files:*)"

    def __init__(self, command: list[str] | str | None = None) -> None:
        try:
            self.command = command_from_env("NOMI_WORKFLOWS_CLAUDE_COMMAND", "claude", command=command)
        except InstrumentError as exc:
            raise AdapterError(str(exc)) from exc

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
        argv = [
            *self.command,
            "-p",
            "--output-format",
            "json",
            "--no-session-persistence",
            "--permission-mode",
            "dontAsk",
            "--permission-prompts",
            "none",
            "--tools",
            "Read,Grep,Glob,Bash",
            "--allowedTools",
            self._ALLOWED_TOOLS,
        ]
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
            raise AdapterError(f"Claude Code command was not found: {self.command[0]}") from error
        except subprocess.TimeoutExpired as error:
            raise AdapterError(f"Claude Code adapter timed out after {request.timeout_seconds}s") from error
        except OSError as error:
            raise AdapterError(f"Claude Code could not run: {error}") from error

        envelope = _parse_envelope(completed.stdout or "")
        if completed.returncode != 0 or (envelope is not None and envelope.get("is_error") is True):
            detail = ""
            if isinstance(envelope, dict):
                detail = str(envelope.get("result") or envelope.get("error") or "").strip()
            if not detail:
                detail = _diagnostic(completed.stderr or "", completed.stdout or "")
            raise AdapterError(
                f"Claude Code failed (exit {completed.returncode}, is_error={bool(envelope and envelope.get('is_error'))}): "
                f"{detail[-500:] or 'no diagnostic output'}"
            )
        if envelope is None or envelope.get("type") != "result":
            detail = _diagnostic(completed.stderr or "", completed.stdout or "")
            raise AdapterError(f"Claude Code did not return a JSON result envelope: {detail[-500:] or 'empty output'}")

        structured = envelope.get("structured_output")
        if isinstance(structured, dict):
            data = structured
            raw_text = json.dumps(data, ensure_ascii=False)
        else:
            text = envelope.get("result")
            if not isinstance(text, str) or not text.strip():
                raise AdapterError("Claude Code result envelope contained no final text")
            data = _extract_json(text)
            raw_text = text
        if request.schema is not None:
            try:
                jsonschema.validate(data, request.schema)
            except jsonschema.ValidationError as error:
                raise AdapterError(f"Claude Code structured output failed schema validation: {error.message}") from error

        usage: dict[str, Any] = {"duration_seconds": round(time.monotonic() - started, 3)}
        reported = {
            key: envelope[key]
            for key in ("duration_ms", "duration_api_ms", "num_turns", "total_cost_usd", "usage")
            if envelope.get(key) is not None
        }
        if reported:
            usage["reported"] = reported
        return AgentResponse(data=data, raw_text=raw_text, usage=usage)
