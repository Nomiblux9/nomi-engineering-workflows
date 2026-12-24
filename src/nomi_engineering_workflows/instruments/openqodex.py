from __future__ import annotations

import json
import shutil
import subprocess
from typing import Any

from ..snapshot import isolated_env
from .base import InstrumentError, InstrumentRequest, InstrumentResponse, instrument_command

_SEVERITIES = {
    "critical": "critical",
    "high": "high",
    "major": "high",
    "medium": "medium",
    "minor": "medium",
    "low": "low",
    "nitpick": "low",
    "info": "low",
}
_CATEGORIES = {
    "bug": "bug",
    "logic": "bug",
    "correctness": "bug",
    "reliability": "bug",
    "security": "security",
    "concurrency": "concurrency",
    "performance": "performance",
    "maintainability": "maintainability",
    "quality": "maintainability",
    "test": "test",
    "tests": "test",
    "style": "style",
    "documentation": "documentation",
    "docs": "documentation",
    "other": "other",
}


def _text(value: Any) -> str:
    return value.strip() if isinstance(value, str) else ""


def _diagnostic(stderr: str, stdout: str, limit: int = 800) -> str:
    parts = []
    if (stdout or "").strip():
        parts.append("stdout: " + stdout.strip()[:limit])
    if (stderr or "").strip():
        parts.append("stderr: " + stderr.strip()[-limit:])
    return "\n".join(parts)


def _title_from_text(text: str) -> str:
    for line in text.splitlines():
        candidate = line.strip().lstrip("#-* ").strip()
        if candidate:
            return candidate if len(candidate) <= 160 else candidate[:157].rstrip() + "..."
    return "OpenQodeX finding"


def _normalize_finding(item: dict[str, Any], index: int) -> dict[str, Any]:
    raw_severity = _text(item.get("severity")).lower()
    raw_category = _text(item.get("category")).lower()
    description = _text(item.get("description"))
    problem = _text(item.get("problem"))
    consequence = _text(item.get("consequence"))
    fix = _text(item.get("fix"))
    suggested_change = item.get("suggested_change")
    source = _text(item.get("source"))
    origin = _text(item.get("origin"))
    line_number = item.get("line_number")
    line = line_number if isinstance(line_number, int) and line_number > 0 else 0
    evidence: dict[str, Any] = {
        "origin": origin or None,
        "confidence": item.get("confidence"),
        "source": source or None,
        "line_end": item.get("line_end"),
    }
    for key, value in (("description", description), ("problem", problem), ("consequence", consequence)):
        if value:
            evidence[key] = value
    if item.get("notes"):
        evidence["notes"] = item.get("notes")
    if suggested_change is not None:
        evidence["suggested_change"] = suggested_change
    method = "static-analysis" if origin == "scanner" else "agent-review"
    return {
        "rule_id": source or "OPENQODEX",
        "severity": _SEVERITIES.get(raw_severity, "low"),
        "category": _CATEGORIES.get(raw_category, "other"),
        "file": _text(item.get("file_path")) or "<unknown>",
        "line": line,
        "title": _text(item.get("title")) or problem or _title_from_text(description),
        "evidence": evidence,
        "verification": {
            "method": method,
            "status": "unverified",
            "rationale": "Reported by OpenQodeX; not independently verified by this runner.",
        },
        "suggestion": fix or _text(suggested_change) or description or "Review the OpenQodeX finding.",
        "source_tool": "openqodex",
        "origin": origin or None,
        "raw_index": index,
        "raw_severity": raw_severity or None,
        "raw_category": raw_category or None,
    }


class OpenQodexInstrument:
    """Run OpenQodeX as an optional advisory instrument.

    The default command is ``openqodex``. Override it with
    NOMI_WORKFLOWS_OPENQODEX_COMMAND as a JSON list or shell-like string, or
    pass ``command=`` explicitly. The runner invokes ``review --uncommitted`` so
    the reviewed scope matches this workflow's working-tree scope, writes all
    native reports under the run directory, and reads ``report.json``. Native
    reports and the normalized findings stay advisory.
    """

    name = "openqodex"

    def __init__(self, command: list[str] | str | None = None) -> None:
        self.command = instrument_command("NOMI_WORKFLOWS_OPENQODEX_COMMAND", "openqodex", command=command)

    def review(self, request: InstrumentRequest) -> InstrumentResponse:
        repo = request.repo.resolve()
        artifacts = (request.run_dir / "instruments").resolve()
        artifacts.mkdir(parents=True, exist_ok=True)
        report_dir = artifacts / "openqodex"
        if report_dir.exists():
            shutil.rmtree(report_dir)
        report_json = report_dir / "report.json"
        stdout_log = artifacts / "openqodex.stdout.log"
        stderr_log = artifacts / "openqodex.stderr.log"
        for path in (stdout_log, stderr_log):
            if path.exists():
                path.unlink()

        argv = [
            *self.command,
            "review",
            "--cwd",
            str(repo),
            "--uncommitted",
            "--report-dir",
            str(report_dir),
            "--no-install",
            "--no-color",
            "--quiet",
        ]
        env = isolated_env()
        env["NO_COLOR"] = "1"
        env["OPENQODEX_TELEMETRY"] = "0"
        env["OPENQODEX_AUTO_UPDATE"] = "0"
        metadata: dict[str, Any] = {
            "command": argv,
            "raw_output": str(report_json),
            "report_dir": str(report_dir),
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
            raise InstrumentError(f"OpenQodeX command was not found: {self.command[0]}", metadata=metadata) from exc
        except subprocess.TimeoutExpired as exc:
            stdout = exc.stdout.decode("utf-8", "replace") if isinstance(exc.stdout, bytes) else (exc.stdout or "")
            stderr = exc.stderr.decode("utf-8", "replace") if isinstance(exc.stderr, bytes) else (exc.stderr or "")
            stdout_log.write_text(stdout, encoding="utf-8")
            stderr_log.write_text(stderr, encoding="utf-8")
            metadata.update({"error": f"timed out after {request.timeout_seconds}s", "returncode": None})
            raise InstrumentError(f"OpenQodeX timed out after {request.timeout_seconds}s", metadata=metadata) from exc
        except OSError as exc:
            stdout_log.write_text("", encoding="utf-8")
            stderr_log.write_text(str(exc), encoding="utf-8")
            raise InstrumentError(f"OpenQodeX could not run: {exc}", metadata=metadata) from exc

        stdout_log.write_text(completed.stdout or "", encoding="utf-8")
        stderr_log.write_text(completed.stderr or "", encoding="utf-8")
        metadata["returncode"] = completed.returncode
        # Exit 1 is a configured block-on-severity finding, not an instrument failure.
        if completed.returncode not in {0, 1}:
            diagnostic = _diagnostic(completed.stderr or "", completed.stdout or "")
            metadata["error"] = diagnostic
            raise InstrumentError(
                f"OpenQodeX failed (exit {completed.returncode}): {diagnostic or 'no diagnostic output'}",
                metadata=metadata,
            )
        try:
            data = json.loads(report_json.read_text(encoding="utf-8-sig"))
        except FileNotFoundError as exc:
            raise InstrumentError(
                f"OpenQodeX did not write its JSON report: {report_json}",
                metadata=metadata,
            ) from exc
        except (OSError, json.JSONDecodeError) as exc:
            raise InstrumentError(f"OpenQodeX produced invalid JSON report: {exc}", metadata=metadata) from exc
        if not isinstance(data, dict) or not isinstance(data.get("findings"), list):
            raise InstrumentError("OpenQodeX report.json must be an object with a findings array", metadata=metadata)
        if data.get("kind") not in (None, "review"):
            raise InstrumentError(f"OpenQodeX report has unexpected kind: {data.get('kind')!r}", metadata=metadata)
        if not all(isinstance(item, dict) for item in data["findings"]):
            raise InstrumentError("OpenQodeX findings must be JSON objects", metadata=metadata)

        completion = data.get("completion") if isinstance(data.get("completion"), dict) else {}
        completion_status = _text(completion.get("status")).lower()
        if completion_status in {"failed", "unavailable"}:
            message = _text(data.get("summary")) or f"OpenQodeX reported completion status {completion_status}"
            metadata.update({"outcome": completion_status, "error": message})
            raise InstrumentError(message, metadata=metadata)
        status = "COMPLETED" if completion_status in {"", "complete"} else "PARTIAL"
        findings = [_normalize_finding(item, index) for index, item in enumerate(data["findings"])]

        metadata.update(
            {
                "status": status,
                "outcome": completion_status or "complete",
                "verdict": data.get("verdict"),
                "report_summary": data.get("summary"),
                "findings_count": len(findings),
                "counts": {
                    key: len(data[key]) if isinstance(data.get(key), list) else data.get(key, 0)
                    for key in ("possible", "low_confidence", "outside_change", "not_reviewed", "dropped", "observations")
                },
            }
        )
        for key, filename in (("report_markdown", "report.md"), ("report_html", "report.html"), ("report_sarif", "report.sarif")):
            candidate = report_dir / filename
            if candidate.is_file():
                metadata[key] = str(candidate)
        reviewer = completion.get("reviewer") if isinstance(completion.get("reviewer"), dict) else {}
        if reviewer:
            metadata["reviewer"] = {key: reviewer.get(key) for key in ("driver", "version", "effort", "rounds") if reviewer.get(key) is not None}
            if isinstance(reviewer.get("usage"), dict):
                metadata["usage"] = reviewer["usage"]
        return InstrumentResponse(findings=findings, metadata=metadata)
