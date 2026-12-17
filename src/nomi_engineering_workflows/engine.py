from __future__ import annotations

import copy
import fnmatch
import json
import os
import shutil
import subprocess
import tempfile
import time
from contextlib import contextmanager
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping

import jsonschema
import yaml

from .adapters import AdapterError, AgentAdapter, AgentRequest
from .snapshot import WorkflowError, capture, git, isolated_env
from .instruments import AdvisoryInstrument, InstrumentError, InstrumentRequest, InstrumentResponse

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_EXCLUDES = ["**/bin/**", "**/obj/**", "**/__pycache__/**", "**/*.pyc"]
DEFAULT_DOCS = ["README.md", "CHANGELOG.md", "CONTRIBUTING.md", "docs/*.md", "docs/*.rst"]


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def workflow_dir(name: str, home: Path | None = None) -> Path:
    root = home or Path(os.environ.get("NOMI_WORKFLOWS_HOME", PROJECT_ROOT))
    path = root / "workflows" / name
    if not (path / "workflow.yaml").is_file():
        raise WorkflowError(f"Unknown workflow {name!r}: {path / 'workflow.yaml'} not found")
    return path


def load_manifest(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as handle:
        data = yaml.safe_load(handle)
    if not isinstance(data, dict):
        raise WorkflowError("workflow.yaml must contain a mapping")
    for field in ("schema", "name", "version", "steps"):
        if field not in data:
            raise WorkflowError(f"workflow.yaml is missing {field!r}")
    if data["schema"] != 1:
        raise WorkflowError(f"Unsupported workflow schema: {data['schema']!r}")
    if not isinstance(data["steps"], list) or not data["steps"]:
        raise WorkflowError("workflow.yaml must define at least one step")
    ids = [step.get("id") for step in data["steps"]]
    if any(not isinstance(step_id, str) for step_id in ids) or len(ids) != len(set(ids)):
        raise WorkflowError("workflow steps need unique string ids")
    return data


def load_profile(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as handle:
        data = yaml.safe_load(handle)
    if not isinstance(data, dict) or not data.get("name"):
        raise WorkflowError("Project profile must be a mapping with a name")
    if "gates" not in data or not isinstance(data["gates"], dict):
        raise WorkflowError("Project profile must define gates")
    return data


def _normalize_pattern(pattern: str) -> str:
    value = pattern.strip().replace("\\", "/")
    while value.startswith("./"):
        value = value[2:]
    return value.lstrip("/")


def _is_excluded(path: str, patterns: list[str]) -> bool:
    normalized = path.replace("\\", "/")
    return any(fnmatch.fnmatchcase(normalized, p) for p in patterns)


def _read_exclusions(path: Path) -> list[str]:
    if not path.is_file():
        return []
    result: list[str] = []
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if line and not line.startswith("#"):
            result.append(_normalize_pattern(line))
    return result


def collect_scope(
    repo: Path, profile: dict[str, Any], *, mode: str = "auto",
    base: str | None = None, head: str | None = None,
) -> dict[str, Any]:
    with tempfile.TemporaryDirectory(prefix="nomi-scope-") as tmp:
        return _scope(repo, Path(tmp).resolve() / "snapshot", profile, mode, base, head)


def _scope(
    repo: Path, snapshot: Path, profile: dict[str, Any],
    mode: str, base: str | None, head: str | None,
) -> dict[str, Any]:
    identity = capture(repo.resolve(), snapshot, mode, base, head)
    changed = identity.pop("changed_files")
    repo_root = Path(identity["repository"])

    def metadata_path(relative):
        path = snapshot / relative
        if not path.resolve().is_relative_to(snapshot):
            raise WorkflowError(f"Invalid metadata path: {relative}")
        # Ignored local metadata is a separate input, never overlay tracked source files.
        if not path.exists() and git(repo_root, "check-ignore", "--", relative, allow_missing=True):
            local = repo_root / relative
            if local.is_file() and local.resolve().is_relative_to(repo_root):
                path.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(local, path)
        return path

    local_patterns: list[str] = []
    exclusions_file = profile.get("exclusions_file")
    if exclusions_file:
        local_patterns = _read_exclusions(metadata_path(exclusions_file))
    patterns = [_normalize_pattern(p) for p in profile.get("exclude_globs", [])] + local_patterns + DEFAULT_EXCLUDES
    included = sorted(p for p in changed if not _is_excluded(p, patterns))
    excluded = sorted(p for p in changed if _is_excluded(p, patterns))

    context_file = profile.get("context_file")
    context_text: str | None = None
    context_path: str | None = None
    if context_file:
        candidate = metadata_path(context_file)
        context_path = str(context_file)
        if candidate.is_file():
            text = candidate.read_text(encoding="utf-8").strip()
            if text:
                context_text = text

    docs = profile.get("docs_only_globs", DEFAULT_DOCS)
    if not isinstance(docs, list) or not all(isinstance(pattern, str) for pattern in docs):
        raise WorkflowError("docs_only_globs must be a list of paths or glob patterns")
    # Include both endpoints of renames and excluded changes in the skip decision.
    docs_only = identity.pop("regular_files_only") and bool(included) and all(
        _is_excluded(path, docs) for path in changed
    )
    return {
        **identity,
        "changed_files": included,
        "excluded_files": excluded,
        "docs_only": docs_only,
        "context_status": "provided" if context_text else "not_reviewed",
        "context_file": context_path,
        "context_text": context_text,
        "exclusion_patterns": patterns,
    }


@contextmanager
def _review_copy(snapshot: Path):
    # Some CLIs leave caches or change files. Do not leak those edits into a later step.
    with tempfile.TemporaryDirectory(prefix="nomi-advisory-") as tmp:
        checkout = Path(tmp).resolve() / "repo"
        shutil.copytree(snapshot, checkout, symlinks=True)
        yield checkout


def _copy_workspace(source: Path, target: Path, exclude_names: list[str]) -> None:
    excluded = {name.lower() for name in exclude_names}

    def ignore(_directory: str, names: list[str]) -> set[str]:
        return {name for name in names if name.lower() in excluded or name == "__pycache__"}

    shutil.copytree(source, target, ignore=ignore, symlinks=True)
    # A link inside a monorepo may point outside a gate's narrower source subtree.
    for directory, folders, files in os.walk(target):
        for name in folders + files:
            path = Path(directory, name)
            if path.is_symlink() and not path.resolve().is_relative_to(target):
                raise WorkflowError(f"Symlink escapes gate copy: {path.relative_to(target)}")


def run_project_gate(
    repo_root: Path,
    profile: dict[str, Any],
    gate_id: str,
    run_dir: Path,
) -> tuple[dict[str, Any], str]:
    gate = profile.get("gates", {}).get(gate_id)
    if not isinstance(gate, dict):
        gate = {}
    argv = gate.get("command")
    command = [str(part) for part in argv] if isinstance(argv, list) else []
    source = (repo_root / gate.get("source", ".")).resolve()
    timeout = int(gate.get("timeout_seconds", 1800))
    temp_dir: Path | None = None
    started = time.monotonic()
    stdout = ""
    stderr = ""
    returncode: int | None = None
    error: str | None = None
    try:
        if not command:
            raise WorkflowError(f"Gate {gate_id!r} is missing or has an empty command")
        if not source.is_relative_to(repo_root) or not source.is_dir():
            raise WorkflowError(f"Gate source does not exist: {source}")
        temp_dir = Path(tempfile.mkdtemp(prefix="nomi-review-")).resolve()
        work_root = temp_dir / "workspace"
        exclude = gate.get("copy_exclude", [".git", ".scratch", ".local"]) if gate.get("disposable_copy", True) else []
        _copy_workspace(source, work_root, list(exclude))
        cwd = (work_root / gate.get("cwd", ".")).resolve()
        if not cwd.is_relative_to(work_root):
            raise WorkflowError("Gate cwd escapes the snapshot")
        env = isolated_env()
        for name in gate.get("unset_env", []):
            env.pop(name, None)
        for name, value in gate.get("env", {}).items():
            env[str(name)] = str(value)
        try:
            completed = subprocess.run(
                command,
                cwd=str(cwd),
                env=env,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=timeout,
                check=False,
            )
            returncode = completed.returncode
            stdout = completed.stdout or ""
            stderr = completed.stderr or ""
        except FileNotFoundError as exc:
            error = f"command not found: {exc.filename}"
        except subprocess.TimeoutExpired as exc:
            stdout = exc.stdout.decode("utf-8", "replace") if isinstance(exc.stdout, bytes) else (exc.stdout or "")
            stderr = exc.stderr.decode("utf-8", "replace") if isinstance(exc.stderr, bytes) else (exc.stderr or "")
            error = f"timed out after {timeout}s"
        except OSError as exc:
            error = str(exc)
    except (WorkflowError, OSError) as exc:
        error = str(exc)
    finally:
        if temp_dir is not None and temp_dir.exists():
            shutil.rmtree(temp_dir, ignore_errors=True)

    run_dir.mkdir(parents=True, exist_ok=True)
    stdout_log = run_dir / f"{gate_id}.stdout.log"
    stderr_log = run_dir / f"{gate_id}.stderr.log"
    stdout_log.write_text(stdout, encoding="utf-8")
    stderr_log.write_text(stderr, encoding="utf-8")
    status = "PASS" if error is None and returncode == 0 else "BLOCKED"
    result = {
        "status": status,
        "command": command,
        "returncode": returncode,
        "duration_seconds": round(time.monotonic() - started, 3),
        "stdout_log": str(stdout_log),
        "stderr_log": str(stderr_log),
        "stdout_tail": stdout[-4000:],
        "stderr_tail": stderr[-4000:],
        "error": error,
    }
    return result, status


def _schema_path(workflow: Path, relative: str) -> dict[str, Any]:
    return read_json(workflow / relative)


def _rule_catalog(workflow: Path) -> str:
    rules_dir = workflow / "rules"
    if not rules_dir.is_dir():
        return ""
    parts: list[str] = []
    for path in sorted(rules_dir.rglob("*.md")):
        if path.name.lower() == "readme.md":
            continue
        parts.append(path.read_text(encoding="utf-8"))
    return "\n\n---\n\n".join(parts)


def _run_agent_step(
    adapter: AgentAdapter | None,
    step_id: str,
    prompt: str,
    schema: dict[str, Any] | None,
    cwd: Path,
    run_dir: Path,
    timeout: int,
) -> tuple[dict[str, Any] | None, dict[str, Any]]:
    if adapter is None:
        return None, {"status": "NOT_RUN", "reason": "no agent adapter selected"}
    started = time.monotonic()
    try:
        with _review_copy(cwd) as checkout:
            response = adapter.invoke(
                AgentRequest(
                    step_id=step_id,
                    prompt=prompt,
                    schema=schema,
                    cwd=checkout,
                    run_dir=run_dir,
                    timeout_seconds=timeout,
                )
            )
        record = {
            "status": "COMPLETED",
            "duration_seconds": round(time.monotonic() - started, 3),
            "usage": response.usage,
        }
        return response.data, record
    except AdapterError as exc:
        return None, {"status": "ERROR", "duration_seconds": round(time.monotonic() - started, 3), "error": str(exc)}
    except Exception as exc:  # an advisory step must not hide deterministic results
        return None, {"status": "ERROR", "duration_seconds": round(time.monotonic() - started, 3), "error": str(exc)}


def _run_instrument(
    instrument: AdvisoryInstrument,
    request: InstrumentRequest,
) -> tuple[InstrumentResponse | None, dict[str, Any]]:
    started = time.monotonic()
    try:
        with _review_copy(request.repo) as checkout:
            response = instrument.review(replace(request, repo=checkout, scope=copy.deepcopy(request.scope)))
        metadata = dict(response.metadata)
        status = str(metadata.pop("status", "COMPLETED"))
        record = {
            **metadata,
            "status": status,
            "duration_seconds": round(time.monotonic() - started, 3),
            "findings_count": len(response.findings),
        }
        return response, record
    except InstrumentError as exc:
        return None, {
            **exc.metadata,
            "status": "ERROR",
            "duration_seconds": round(time.monotonic() - started, 3),
            "findings_count": 0,
            "error": str(exc),
        }
    except Exception as exc:  # an advisory instrument must not hide deterministic results
        return None, {
            "status": "ERROR",
            "duration_seconds": round(time.monotonic() - started, 3),
            "findings_count": 0,
            "error": str(exc),
        }


def merge_verification(
    semantic: dict[str, Any] | None,
    verification: dict[str, Any] | None,
    *,
    warnings: list[str] | None = None,
) -> list[dict[str, Any]]:
    """Only a unique, in-range second-pass decision may change a candidate's status."""
    findings = copy.deepcopy((semantic or {}).get("findings", []))
    if not isinstance(findings, list):
        return []
    warnings = warnings if warnings is not None else []
    by_index = {}
    verifications = (verification or {}).get("verifications", [])
    if not isinstance(verifications, list):
        warnings.append("invalid verifications array")
        verifications = []
    for item in verifications:
        index = item.get("finding_index") if isinstance(item, dict) else None
        if type(index) is not int or not 0 <= index < len(findings):
            warnings.append(f"invalid finding_index: {index!r}")
        elif index in by_index:
            warnings.append(f"duplicate finding_index: {index}")
            by_index[index] = None
        else:
            by_index[index] = item
    for index, finding in enumerate(findings):
        if not isinstance(finding, dict):
            continue
        finding["verification"] = {"method": "agent-review", "status": "unverified"}
        verdict = by_index.get(index)
        if index not in by_index:
            warnings.append(f"missing finding_index: {index}")
        if verdict:
            if (verdict.get("status") not in ("confirmed", "refuted", "unverified")
                    or verdict.get("method") not in ("static-analysis", "execution", "code-trace")
                    or not isinstance(verdict.get("rationale"), str) or not verdict["rationale"].strip()):
                warnings.append(f"invalid verification for finding_index: {index}")
                continue
            finding["verification"] = {key: verdict[key] for key in ("method", "status", "rationale")}
            if "evidence" in verdict:
                finding["verification"]["verification_evidence"] = verdict["evidence"]
    return findings


def _aggregate(gates: list[dict[str, Any]]) -> dict[str, Any]:
    if not gates:
        return {"status": "NOT_RUN", "command": [], "returncode": None, "duration_seconds": 0.0,
                "stdout_log": None, "stderr_log": None, "gates": []}
    # Keep the legacy command/log fields aligned with the first failure (or first gate).
    representative = next((g for g in gates if g["status"] != "PASS"), gates[0])
    return {**representative, "gates": gates,
            "duration_seconds": round(sum(g["duration_seconds"] for g in gates), 3)}


def _md_cell(value: Any) -> str:
    text = "" if value is None else str(value)
    return " ".join(text.split()).replace("|", "\\|")


def _render_markdown(review: dict[str, Any]) -> str:
    scope = review["scope"]
    deterministic = review["deterministic"]
    advisory = review["advisory"]
    lines: list[str] = []
    lines.append(f"# Code Review Report — {review['run_id']}")
    lines.append("")
    lines.append("## 1. pstack-style orchestration, scope, and Spec status")
    lines.append("")
    lines.append(f"- Workflow: `{review['workflow']}` v{review['workflow_version']}")
    lines.append(f"- Strategy: {review['orchestration']['strategy']}")
    lines.append(f"- Rationale: {review['orchestration']['rationale']}")
    lines.append(f"- Repository: `{scope['repository']}` at `{scope['head']}`")
    if "tree" in scope:
        lines.append(f"- Snapshot: `{scope['mode']}` base `{scope['base'] or 'empty'}` tree `{scope['tree']}`")
    lines.append(f"- Spec context: `{scope['context_status']}`")
    lines.append(f"- Docs-only change: `{scope['docs_only']}`")
    lines.append("- Changed files in scope:")
    if scope["changed_files"]:
        lines.extend(f"  - `{path}`" for path in scope["changed_files"])
    else:
        lines.append("  - (none)")
    lines.append("- Excluded from review:")
    if scope["excluded_files"]:
        lines.extend(f"  - `{path}`" for path in scope["excluded_files"])
    else:
        lines.append("  - (none matched changed files)")
    lines.append("")
    lines.append("## 2. Deterministic Pyramid evidence")
    lines.append("")
    lines.append(f"- Gate status: **{deterministic['status']}**")
    for gate in deterministic.get("gates", [deterministic]):
        if "step_id" in gate:
            lines.append(f"### {gate['step_id']} ({gate['gate']}) — {gate['status']}")
        lines.append(f"- Command: `{' '.join(gate['command'])}`")
        lines.append(f"- Exit code: `{gate['returncode']}`")
        lines.append(f"- Duration: {gate['duration_seconds']}s")
        if gate.get("error"):
            lines.append(f"- Error: {gate['error']}")
        if gate.get("stdout_log"):
            lines.append(f"- stdout log: `{gate['stdout_log']}`")
            lines.append(f"- stderr log: `{gate['stderr_log']}`")
        if gate.get("stdout_tail"):
            lines.append("")
            lines.append("```text")
            lines.append(gate["stdout_tail"].rstrip())
            lines.append("```")
        if gate.get("stderr_tail"):
            lines.append("")
            lines.append("stderr tail:")
            lines.append("```text")
            lines.append(gate["stderr_tail"].rstrip())
            lines.append("```")
        lines.append("")
    lines.append("## 3. Advisory findings and instruments")
    lines.append("")
    lines.append(f"- Adapter: `{advisory['adapter']}`")
    lines.append(f"- Advisory status: **{advisory['status']}**")
    for name, record in advisory.get("steps", {}).items():
        lines.append(f"- {name}: {record['status']}")
        for warning in record.get("warnings", []):
            lines.append(f"  - {_md_cell(warning)}")
        if record.get("error"):
            lines.append("  - " + _md_cell(record["error"]))
    lines.append("- Advisory instruments:")
    instruments = advisory.get("instruments", {})
    if isinstance(instruments, dict) and instruments:
        for name, record in instruments.items():
            if not isinstance(record, dict):
                continue
            parts = [f"**{record.get('status', '?')}**", f"{record.get('findings_count', 0)} finding(s)"]
            duration = record.get("duration_seconds")
            if isinstance(duration, (int, float)):
                parts.append(f"{duration}s")
            warnings = record.get("warnings")
            if isinstance(warnings, list) and warnings:
                parts.append(f"{len(warnings)} warning(s)")
            if record.get("error"):
                parts.append("error: " + _md_cell(record["error"])[:300])
            elif record.get("reason"):
                parts.append(_md_cell(record["reason"]))
            if record.get("raw_output"):
                parts.append(f"output: `{record['raw_output']}`")
            lines.append(f"  - `{name}` — " + "; ".join(parts))
    else:
        lines.append("  - (none)")
    findings = advisory.get("findings", [])
    if findings:
        lines.append("")
        lines.append("| # | Source | Severity | Verification | File:line | Rule | Title |")
        lines.append("|---|---|---|---|---|---|---|")
        for index, finding in enumerate(findings):
            verification = finding.get("verification", {}) if isinstance(finding, dict) else {}
            source = finding.get("source_tool") or advisory.get("adapter", "?")
            lines.append(
                f"| {index} | {_md_cell(source)} | {_md_cell(finding.get('severity', '?'))} | "
                f"{_md_cell(verification.get('status', 'unverified'))} | "
                f"`{_md_cell(str(finding.get('file', '?')) + ':' + str(finding.get('line', '?')))}` | "
                f"{_md_cell(finding.get('rule_id', '—'))} | {_md_cell(finding.get('title', ''))} |"
            )
        lines.append("")
        lines.append("Advisory findings from AI agents or review instruments do not by themselves change the deterministic verdict.")
    else:
        lines.append("- No advisory findings were produced (or the advisory steps did not run).")
    lines.append("")
    lines.append("## 4. Constraint Candidates")
    lines.append("")
    candidates = advisory.get("constraint_candidates", [])
    if candidates:
        for candidate in candidates:
            lines.append(
                f"- [{candidate.get('priority', '?')}] **{candidate.get('title', '')}** → "
                f"{candidate.get('recommended_layer', '?')}: {candidate.get('description', '')}"
            )
    else:
        lines.append("NONE")
    lines.append("")
    lines.append("## 5. Blockers and verdict")
    lines.append("")
    blockers = review.get("blockers", [])
    if blockers:
        lines.extend(f"- {blocker}" for blocker in blockers)
    else:
        lines.append("- No deterministic blockers.")
    if review.get("user_override"):
        lines.append(f"- USER OVERRIDE: {review['user_override'].get('reason', '')}")
    lines.append("")
    lines.append(f"### VERDICT: {review['verdict']}")
    lines.append("")
    lines.append("This review task is read-only: no source was modified and nothing was staged, committed, pushed, or submitted as a PR.")
    lines.append("")
    return "\n".join(lines)


def generate_report(review: dict[str, Any], out_dir: Path, workflow: Path) -> tuple[Path, Path]:
    review_schema = read_json(workflow / "schemas" / "review.schema.json")
    jsonschema.validate(review, review_schema)
    out_dir.mkdir(parents=True, exist_ok=True)
    json_path = out_dir / "review.json"
    md_path = out_dir / "report.md"
    write_json(json_path, review)
    md_path.write_text(_render_markdown(review), encoding="utf-8")
    return json_path, md_path


def run_review(
    workflow: str,
    repo: str | Path,
    project_profile: str | Path,
    out_dir: str | Path,
    adapter: AgentAdapter | None = None,
    user_override_reason: str | None = None,
    home: Path | None = None,
    instruments: Mapping[str, AdvisoryInstrument] | None = None,
    *,
    mode: str = "auto",
    base: str | None = None,
    head: str | None = None,
) -> tuple[dict[str, Any], Path, Path]:
    wf_dir = workflow_dir(workflow, home)
    manifest = load_manifest(wf_dir / "workflow.yaml")
    if manifest["name"] != workflow:
        raise WorkflowError("Workflow manifest name does not match directory/request")
    profile_path = Path(project_profile).resolve()
    profile = load_profile(profile_path)
    with tempfile.TemporaryDirectory(prefix="nomi-snapshot-") as tmp:
        snapshot = Path(tmp).resolve() / "repo"
        scope = _scope(Path(repo), snapshot, profile, mode, base, head)
        return _execute(wf_dir, manifest, profile, scope, snapshot, Path(out_dir).resolve(),
                        adapter, instruments, user_override_reason)


def _execute(wf_dir, manifest, profile, scope, repo_root, out_path, adapter, instruments, user_override_reason):
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    write_json(out_path / "steps" / "collect_context.json", scope)
    orchestration_cfg = profile.get("orchestration", {})
    strategy = orchestration_cfg.get("strategy", "pstack-style evidence-first baseline review")
    rationale = orchestration_cfg.get(
        "rationale",
        "Run the project's full deterministic baseline, then collect optional advisory semantic evidence; deterministic failures cannot be waived.",
    )

    steps: dict[str, Any] = {step["id"]: {"type": step["type"], "status": "PENDING"} for step in manifest["steps"]}
    gates = []
    deterministic = _aggregate(gates)
    semantic: dict[str, Any] | None = None
    verification: dict[str, Any] | None = None
    adapter_name = adapter.name if adapter is not None else "none"
    advisory_steps: dict[str, Any] = {}
    instrument_map = dict(instruments or {})
    instrument_records: dict[str, dict[str, Any]] = {}
    instrument_findings: list[dict[str, Any]] = []

    if scope["docs_only"]:
        steps["collect_context"]["status"] = "COMPLETED"
        for step in manifest["steps"]:
            if step["type"] in {"project_gate", "agent", "review_instrument"}:
                steps[step["id"]]["status"] = "SKIPPED"
            if step["type"] == "review_instrument":
                instrument_records[str(step["instrument"])] = {
                    "status": "SKIPPED",
                    "duration_seconds": 0.0,
                    "findings_count": 0,
                    "reason": "docs-only change",
                }
        steps["filter_findings"]["status"] = "COMPLETED"
        steps["generate_report"]["status"] = "PENDING"
        advisory_status = "NOT_RUN"
        blockers: list[str] = []
        verdict = "SKIPPED"
    else:
        steps["collect_context"]["status"] = "COMPLETED"
        for step in manifest["steps"]:
            if step["type"] == "project_gate":
                log_dir = out_path if not gates else out_path / "gates" / str(len(gates) + 1)
                result, status = run_project_gate(repo_root, profile, step["gate"], log_dir)
                gates.append({**result, "step_id": step["id"], "gate": step["gate"]})
                deterministic = _aggregate(gates)
                steps[step["id"]].update(status=status, details=gates[-1])
            elif step["type"] == "agent":
                prompt_path = wf_dir / step["prompt"]
                if not prompt_path.is_file():
                    raise WorkflowError(f"Prompt file not found: {prompt_path}")
                schema = _schema_path(wf_dir, step["response_schema"]) if step.get("response_schema") else None
                prompt = prompt_path.read_text(encoding="utf-8")
                catalog = _rule_catalog(wf_dir)
                if catalog:
                    prompt += "\n\n## Rule catalog\n\n" + catalog
                prompt += "\nInspect the pinned Git index with git diff --cached. The input tree is " + scope["tree"]
                prompt += f"\n\n## Run inputs\n\nRepository root: current directory\nRun output directory: `{out_path}`\n"
                prompt += "\n### Change scope\n\n" + json.dumps(
                    {key: scope[key] for key in ("changed_files", "excluded_files", "docs_only", "context_status")},
                    ensure_ascii=False,
                    indent=2,
                )
                prompt += "\n\n### Project context\n\n" + (scope.get("context_text") or "(context file absent or empty — mark Spec not reviewed)")
                if step["id"] == "verify_findings":
                    if semantic is None:
                        steps[step["id"]]["status"] = "NOT_RUN"
                        advisory_steps[step["id"]] = {"status": "NOT_RUN", "reason": "semantic review produced no data"}
                        continue
                    prompt += "\n\n### Candidate findings to verify\n\n" + json.dumps(semantic, ensure_ascii=False, indent=2)
                prompt += "\n\n### Deterministic gate status\n\n" + json.dumps(
                    {"status": deterministic["status"], "gates": [
                        {key: gate[key] for key in ("step_id", "status", "returncode", "error", "stdout_log", "stderr_log")}
                        for gate in gates
                    ]}, ensure_ascii=False
                )
                timeout = int(step.get("timeout_seconds", profile.get("agent_timeout_seconds", 900)))
                data, record = _run_agent_step(adapter, step["id"], prompt, schema, repo_root, out_path, timeout)
                advisory_steps[step["id"]] = record
                steps[step["id"]]["status"] = record["status"]
                if data is not None:
                    if step["id"] == "semantic_review":
                        data = {**data, "findings": merge_verification(data, None)}
                    write_json(out_path / step.get("output", f"{step['id']}.json"), data)
                    if step["id"] == "semantic_review":
                        semantic = data
                    elif step["id"] == "verify_findings":
                        verification = data
            elif step["type"] == "review_instrument":
                name = str(step["instrument"])
                instrument = instrument_map.get(name)
                if instrument is None:
                    steps[step["id"]]["status"] = "NOT_RUN"
                    instrument_records[name] = {
                        "status": "NOT_RUN",
                        "duration_seconds": 0.0,
                        "findings_count": 0,
                        "reason": f"instrument not selected (use --instrument {name})",
                    }
                    continue
                timeout = int(profile.get("instrument_timeout_seconds", 1800))
                response, record = _run_instrument(
                    instrument,
                    InstrumentRequest(
                        step_id=step["id"],
                        repo=repo_root,
                        run_dir=out_path,
                        scope=scope,
                        timeout_seconds=timeout,
                    ),
                )
                instrument_records[name] = record
                steps[step["id"]]["status"] = record["status"]
                if response is not None:
                    instrument_findings.extend(response.findings)
            elif step["type"] == "script":
                if step["run"] in {"collect_context", "filter_findings", "generate_report"}:
                    steps[step["id"]]["status"] = "COMPLETED"
                else:
                    raise WorkflowError(f"Unsupported script step {step.get('run')!r}")

        warnings = []
        merged_findings = merge_verification(semantic, verification, warnings=warnings)
        if warnings:
            record = advisory_steps.setdefault("verify_findings", {"status": "NOT_RUN"})
            record["warnings"] = warnings
            if record["status"] == "COMPLETED":
                record["status"] = steps["verify_findings"]["status"] = "PARTIAL"
        merged_findings.extend(instrument_findings)
        candidates = (semantic or {}).get("constraint_candidates", [])
        if not isinstance(candidates, list):
            candidates = []
        agent_state = "NOT_RUN"
        if semantic is not None or verification is not None:
            agent_state = "COMPLETED" if semantic is not None and verification is not None and not warnings else "PARTIAL"
        elif adapter is not None and any(record.get("status") == "ERROR" for record in advisory_steps.values()):
            agent_state = "ERROR"
        instrument_states = [record.get("status") for record in instrument_records.values()]
        usable = agent_state in {"COMPLETED", "PARTIAL"} or any(
            state in {"COMPLETED", "PARTIAL"} for state in instrument_states
        )
        degraded = agent_state in {"PARTIAL", "ERROR"} or any(
            state in {"PARTIAL", "ERROR"} for state in instrument_states
        )
        if usable and not degraded:
            advisory_status = "COMPLETED"
        elif usable:
            advisory_status = "PARTIAL"
        else:
            advisory_status = "NOT_RUN"
        blockers = []
        if not gates:
            blockers.append("No deterministic gate was run")
        elif (manifest.get("policy", {}).get("deterministic_gate_cannot_be_waived")
              and not any(g["gate"] == "deterministic" for g in gates)):
            blockers.append("Required baseline gate 'deterministic' was not run")
            deterministic["status"] = "BLOCKED"
            deterministic["error"] = blockers[-1]
        for gate in gates:
            if gate["status"] != "PASS":
                detail = gate.get("error") or f"exit code {gate['returncode']}"
                blockers.append(f"{gate['step_id']} ({gate['gate']}) is {gate['status']}: {detail}")
        verdict = "BLOCKED" if blockers else "PASS"
    if scope["docs_only"]:
        merged_findings = []
        candidates = []
    review: dict[str, Any] = {
        "schema_version": "1.0",
        "workflow": manifest["name"],
        "workflow_version": str(manifest["version"]),
        "run_id": run_id,
        "generated_at": utc_now(),
        "orchestration": {"strategy": strategy, "rationale": rationale},
        "scope": {key: scope[key] for key in (
            "repository", "head", "base", "mode", "tree", "changed_files", "excluded_files",
            "docs_only", "context_status", "context_file",
        )},
        "deterministic": deterministic,
        "advisory": {
            "adapter": adapter_name,
            "status": advisory_status if not scope["docs_only"] else "NOT_RUN",
            "findings": merged_findings if not scope["docs_only"] else [],
            "constraint_candidates": candidates if not scope["docs_only"] else [],
            "steps": advisory_steps,
            "instruments": instrument_records,
        },
        "blockers": blockers,
        "verdict": verdict,
        "user_override": None,
        "steps": steps,
    }
    if user_override_reason:
        review["user_override"] = {"reason": user_override_reason, "recorded_at": utc_now()}
        review["verdict"] = "USER_OVERRIDE"
    steps["generate_report"]["status"] = "COMPLETED"
    json_path, md_path = generate_report(review, out_path, wf_dir)
    return review, json_path, md_path
