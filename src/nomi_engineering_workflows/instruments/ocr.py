from __future__ import annotations

import json
import subprocess
from typing import Any

from ..snapshot import isolated_env
from .base import InstrumentError, InstrumentRequest, InstrumentResponse, instrument_command

_CATEGORIES = {
    "bug",
    "security",
    "concurrency",
    "performance",
    "maintainability",
    "test",
    "style",
    "documentation",
    "other",
}
_SEVERITIES = {"critical": "critical", "high": "high", "medium": "medium", "low": "low"}


def _diagnostic(stderr: str, stdout: str, limit: int = 800) -> str:
    parts = []
    if (stdout or "").strip():
        parts.append("stdout: " + stdout.strip()[:limit])
    if (stderr or "").strip():
        parts.append("stderr: " + stderr.strip()[-limit:])
    return "\n".join(parts)


def _text(value: Any) -> str:
    return value.strip() if isinstance(value, str) else ""


def _title_from_content(content: str) -> str:
    for line in content.splitlines():
        candidate = line.strip().lstrip("#-* ").strip()
        if candidate:
            return candidate if len(candidate) <= 160 else candidate[:157].rstrip() + "..."
    return "OCR finding"


def _normalize_comment(comment: dict[str, Any], index: int) -> dict[str, Any]:
    content = _text(comment.get("content"))
    start = comment.get("start_line")
    end = comment.get("end_line")
    line = start if isinstance(start, int) and start > 0 else (end if isinstance(end, int) and end > 0 else 0)
    raw_severity = _text(comment.get("severity")).lower()
    raw_category = _text(comment.get("category")).lower()
    evidence: dict[str, Any] = {
        "existing_code": _text(comment.get("existing_code")),
        "start_line": start,
        "end_line": end,
    }
    if comment.get("evidence") is not None:
        evidence["reported_evidence"] = comment.get("evidence")
    suggestion = _text(comment.get("suggestion_code")) or content or "Review the OCR comment."
    rule_id = _text(comment.get("rule_id")) or _text(comment.get("rule")) or "OCR"
    return {
        "rule_id": rule_id,
        "severity": _SEVERITIES.get(raw_severity, "medium"),
        "category": raw_category if raw_category in _CATEGORIES else "other",
        "file": _text(comment.get("path")) or "<unknown>",
        "line": line,
        "title": _text(comment.get("title")) or _title_from_content(content),
        "evidence": evidence,
        "verification": {
            "method": "agent-review",
            "status": "unverified",
            "rationale": "Reported by OCR; not independently verified by this runner.",
        },
        "suggestion": suggestion,
        "source_tool": "ocr",
        "raw_index": index,
        "raw_severity": raw_severity or None,
        "raw_category": raw_category or None,
    }


class OcrInstrument:
    """Run Alibaba Open Code Review as an optional advisory instrument.

    The default command is ``ocr``. Override it with NOMI_WORKFLOWS_OCR_COMMAND
    as a JSON list or shell-like string, or pass ``command=`` explicitly.
    OCR reviews the working tree in ``--repo`` and writes its JSON result into
    the run directory; this class only normalizes that result and never changes
    the deterministic verdict.
    """

    name = "ocr"

    def __init__(self, command: list[str] | str | None = None) -> None:
        self.command = instrument_command("NOMI_WORKFLOWS_OCR_COMMAND", "ocr", command=command)

    def review(self, request: InstrumentRequest) -> InstrumentResponse:
        repo = request.repo.resolve()
        artifacts = (request.run_dir / "instruments").resolve()
        artifacts.mkdir(parents=True, exist_ok=True)
        raw_path = artifacts / "ocr.json"
        stdout_log = artifacts / "ocr.stdout.log"
        stderr_log = artifacts / "ocr.stderr.log"
        for path in (raw_path, stdout_log, stderr_log):
            if path.exists():
                path.unlink()

        argv = [
            *self.command,
            "review",
            "--repo",
            str(repo),
            "--audience",
            "agent",
            "--format",
            "json",
            "--output",
            str(raw_path),
        ]
        exclusions = [
            pattern
            for pattern in request.scope.get("exclusion_patterns", [])
            if isinstance(pattern, str) and pattern.strip() and "," not in pattern
        ]
        if exclusions:
            argv.extend(["--exclude", ",".join(exclusions)])
        context_file = request.scope.get("context_file")
        if isinstance(context_file, str) and context_file and request.scope.get("context_text"):
            candidate = (repo / context_file).resolve()
            if candidate.is_file():
                argv.extend(["--background-file", str(candidate)])

        env = isolated_env()
        env["NO_COLOR"] = "1"
        metadata: dict[str, Any] = {
            "command": argv,
            "raw_output": str(raw_path),
            "stdout_log": str(stdout_log),
            "stderr_log": str(stderr_log),
        }
        try:
            completed = subprocess.run(
                argv,
                cwd=str(repo),
                env=env,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=request.timeout_seconds,
                check=False,
            )
        except FileNotFoundError as exc:
            stdout_log.write_text("", encoding="utf-8")
            stderr_log.write_text(str(exc), encoding="utf-8")
            raise InstrumentError(f"OCR command was not found: {self.command[0]}", metadata=metadata) from exc
        except subprocess.TimeoutExpired as exc:
            stdout = exc.stdout.decode("utf-8", "replace") if isinstance(exc.stdout, bytes) else (exc.stdout or "")
            stderr = exc.stderr.decode("utf-8", "replace") if isinstance(exc.stderr, bytes) else (exc.stderr or "")
            stdout_log.write_text(stdout, encoding="utf-8")
            stderr_log.write_text(stderr, encoding="utf-8")
            metadata.update({"error": f"timed out after {request.timeout_seconds}s", "returncode": None})
            raise InstrumentError(f"OCR timed out after {request.timeout_seconds}s", metadata=metadata) from exc
        except OSError as exc:
            stdout_log.write_text("", encoding="utf-8")
            stderr_log.write_text(str(exc), encoding="utf-8")
            raise InstrumentError(f"OCR could not run: {exc}", metadata=metadata) from exc

        stdout_log.write_text(completed.stdout or "", encoding="utf-8")
        stderr_log.write_text(completed.stderr or "", encoding="utf-8")
        metadata["returncode"] = completed.returncode
        data: Any = None
        output_error: str | None = None
        try:
            data = json.loads(raw_path.read_text(encoding="utf-8-sig"))
        except FileNotFoundError as exc:
            if completed.returncode == 0:
                raise InstrumentError(
                    f"OCR did not write its JSON output: {raw_path}",
                    metadata=metadata,
                ) from exc
            output_error = str(exc)
        except (OSError, json.JSONDecodeError) as exc:
            if completed.returncode == 0:
                raise InstrumentError(f"OCR produced invalid JSON output: {exc}", metadata=metadata) from exc
            output_error = str(exc)
        if completed.returncode != 0 and not isinstance(data, dict):
            diagnostic = _diagnostic(completed.stderr or "", completed.stdout or "")
            metadata["error"] = diagnostic or output_error or ""
            raise InstrumentError(
                f"OCR failed (exit {completed.returncode}): {diagnostic or output_error or 'no diagnostic output'}",
                metadata=metadata,
            )
        if not isinstance(data, dict):
            raise InstrumentError("OCR JSON output must be an object", metadata=metadata)
        raw_status = _text(data.get("status")).lower()
        manifest = data.get("manifest")
        manifest_status = ""
        if isinstance(manifest, dict):
            manifest_status = (_text(manifest.get("terminal_state")) or _text(manifest.get("status"))).lower()
        if raw_status in {"failed", "error"} or manifest_status == "failed":
            message = _text(data.get("message")) or _text(data.get("error")) or "OCR reported a failed review"
            failed_items: list[Any] = []
            if isinstance(manifest, dict) and isinstance(manifest.get("coverage"), dict):
                coverage_failed = manifest["coverage"].get("failed")
                if isinstance(coverage_failed, list):
                    failed_items = coverage_failed
            metadata.update(
                {
                    "outcome": raw_status or manifest_status or "failed",
                    "error": message,
                    "failed_items": failed_items,
                    "summary": data.get("summary") if isinstance(data.get("summary"), dict) else {},
                    "llm": data.get("llm") if isinstance(data.get("llm"), dict) else {},
                }
            )
            diag = _diagnostic(completed.stderr or "", completed.stdout or "")
            if completed.returncode != 0 and diag:
                metadata["diagnostic"] = diag
            prefix = f"OCR failed (exit {completed.returncode}): " if completed.returncode != 0 else "OCR failed: "
            raise InstrumentError(prefix + message, metadata=metadata)
        if not isinstance(data.get("comments"), list):
            raise InstrumentError("OCR JSON output must contain a comments array", metadata=metadata)
        warnings = data.get("warnings") if isinstance(data.get("warnings"), list) else []
        if raw_status in {"partial", "completed_with_warnings", "completed_with_errors"} or manifest_status == "partial":
            status = "PARTIAL"
        else:
            status = "COMPLETED"
        if warnings and status == "COMPLETED":
            status = "PARTIAL"

        findings: list[dict[str, Any]] = []
        for index, item in enumerate(data["comments"]):
            if not isinstance(item, dict):
                raise InstrumentError("OCR comments must be JSON objects", metadata=metadata)
            findings.append(_normalize_comment(item, index))

        metadata.update(
            {
                "status": status,
                "outcome": raw_status or manifest_status or "unknown",
                "findings_count": len(findings),
                "warnings": warnings,
                "summary": data.get("summary") if isinstance(data.get("summary"), dict) else {},
                "llm": data.get("llm") if isinstance(data.get("llm"), dict) else {},
            }
        )
        if _text(data.get("session_id")):
            metadata["session_id"] = data["session_id"]
        if _text(data.get("message")):
            metadata["message"] = data["message"]
        return InstrumentResponse(findings=findings, metadata=metadata)
