"""Compare project-owned structure diagnostics across the two pinned trees."""
from __future__ import annotations

import fnmatch
import json
import os
import re
import subprocess
import tempfile
import time
from pathlib import Path

import jsonschema

from .errors import WorkflowError
from .snapshot import git, isolated_env

SYMBOL = re.compile(
    r"^\s*(?:(?:export|public|private|protected|internal|static|abstract|final|sealed|async|"
    r"partial|virtual|override|readonly|pub)\s+)*"
    r"(?:class|interface|enum|struct|record|trait|type|namespace|def|function|fn|func|module)\s+\w"
    r"|^\s*(?:public|private|protected|internal)\s+[^=;{}]+\s+\w+\s*\("
)
SOURCE_SUFFIXES = {".py", ".cs", ".java", ".kt", ".js", ".jsx", ".ts", ".tsx", ".go", ".rs", ".cpp", ".h", ".swift"}


def _matches(path: str, patterns: list[str]) -> bool:
    return any(fnmatch.fnmatchcase(path.replace("\\", "/"), pattern) for pattern in patterns)


def inventory(snapshot: Path, patterns: list[str]) -> tuple[list[str], list[str]]:
    paths = sorted(os.fsdecode(path) for path in git(snapshot, "ls-files", "-z").split(b"\0") if path)
    included, excluded = [], []
    for path in paths:
        (excluded if _matches(path, patterns) else included).append(path)
    return included, excluded


def write_index(snapshot: Path, paths: list[str], destination: Path) -> None:
    with destination.open("w", encoding="utf-8", errors="backslashreplace") as index:
        for relative in paths:
            index.write(f"{relative}\n")
            path = snapshot / relative
            if path.suffix.lower() not in SOURCE_SUFFIXES or path.is_symlink():
                continue
            with path.open(encoding="utf-8-sig", errors="replace") as source:
                for line, text in enumerate(source, 1):
                    if SYMBOL.search(text):
                        index.write(f"  {relative}:{line} {text.strip()[:180]}\n")


def _export(snapshot: Path, tree: str | None, destination: Path, include: list[str], exclude: list[str]) -> list[str]:
    destination.mkdir()
    env = isolated_env()
    env["GIT_INDEX_FILE"] = str(destination.with_suffix(".index"))
    git(snapshot, "read-tree", tree or "--empty", env=env)
    entries = git(snapshot, "ls-files", "--stage", "-z", env=env).split(b"\0")
    paths = []
    for entry in filter(None, entries):
        metadata, name = entry.split(b"\t", 1)
        path = os.fsdecode(name)
        if _matches(path, exclude) or not _matches(path, include):
            continue
        if metadata.startswith(b"160000 "):
            raise WorkflowError(f"Cannot materialize submodule in structure input: {path}")
        paths.append(path)
    git(snapshot, "checkout-index", "-z", "--stdin", "--prefix=" + destination.as_posix() + "/",
        env=env, stdin=b"".join(os.fsencode(path) + b"\0" for path in paths))
    for path in paths:
        candidate = destination / path
        if candidate.is_symlink() and not candidate.resolve().is_relative_to(destination):
            raise WorkflowError(f"Symlink escapes structure input: {path}")
    return paths


def _renames(snapshot: Path) -> dict[str, str]:
    fields = iter(git(snapshot, "diff", "--cached", "--name-status", "--find-renames", "-z").split(b"\0"))
    names = {}
    for status in fields:
        if not status:
            break
        old = os.fsdecode(next(fields))
        if status.startswith(b"R"):
            names[old] = os.fsdecode(next(fields))
    return names


def _diagnostics(stdout: str, schema: dict, files: set[str], renames: dict[str, str]) -> dict:
    data = json.loads(stdout)
    jsonschema.validate(data, schema)
    result = {}
    for finding in data["violations"]:
        path = finding["path"]
        if any(item not in files for item in [path, *finding.get("related_paths", [])]):
            raise WorkflowError("Structure diagnostic references a path outside its registered input")
        identity = ("subject", finding["subject"]) if "subject" in finding else ("file", renames.get(path, path))
        key = (finding["rule_id"], identity)
        if key in result:
            raise WorkflowError(f"Duplicate structure diagnostic identity: {key}")
        result[key] = finding
    return result


def _compare(baseline: dict, target: dict, mode: str) -> list[dict]:
    findings = []
    for key, finding in sorted(target.items()):
        old = baseline.get(key)
        if old is None:
            change = "new"
        elif ("magnitude" in old) != ("magnitude" in finding):
            raise WorkflowError(f"Incomparable magnitude for structure diagnostic: {key}")
        elif finding.get("magnitude", 0) > old.get("magnitude", 0):
            change = "worsened"
        else:
            change = "existing"
        if mode == "full" or change != "existing":
            item = {**finding, "change": change}
            if old is not None:
                item["baseline"] = old
            findings.append(item)
    return findings


def _invoke(snapshot: Path, scope: dict, check: dict, side: str, directory: Path, record: dict) -> tuple[str, set[str]]:
    with tempfile.TemporaryDirectory(prefix="nomi-structure-") as tmp:
        root = Path(tmp).resolve()
        # Both invocations use checker assets from the same pinned target tree.
        checker = root / "checker"
        _export(snapshot, scope["tree"], checker, ["*"], [])
        tree = scope["base"] if side == "baseline" else scope["tree"]
        project = root / "input"
        files = _export(snapshot, tree, project, check.get("include_globs", ["*"]), scope["exclusion_patterns"])
        env = isolated_env()
        env.update(NOMI_STRUCTURE_ROOT=str(project))
        output = directory / f"{side}.stdout.json"
        errors = directory / f"{side}.stderr.log"
        record.update(stdout_log=str(output), stderr_log=str(errors), returncode=None)
        with output.open("wb") as stdout, errors.open("wb") as stderr:
            result = subprocess.run(check["command"], cwd=checker, env=env, stdin=subprocess.DEVNULL,
                                    stdout=stdout, stderr=stderr, timeout=check.get("timeout_seconds", 300))
        record["returncode"] = result.returncode
        if result.returncode:
            raise WorkflowError(f"Checker exited with code {result.returncode}")
        return output.read_text(encoding="utf-8"), set(files)


def run_checks(snapshot: Path, scope: dict, checks: object, mode: str, out: Path, schema: dict) -> dict:
    if checks == {}:
        return {"status": "NOT_CONFIGURED", "checks": []}
    if not isinstance(checks, dict):
        return {"status": "BLOCKED", "checks": [], "error": "structure_checks must be a mapping"}
    records = []
    for name, check in checks.items():
        started = time.monotonic()
        record = {"id": str(name), "runs": {}, "violations": [], "status": "BLOCKED"}
        records.append(record)
        try:
            if not isinstance(name, str) or not name.strip() or not isinstance(check, dict):
                raise WorkflowError("Expected a named check mapping")
            command = check.get("command")
            patterns = check.get("include_globs", ["*"])
            timeout = check.get("timeout_seconds", 300)
            if (not isinstance(command, list) or not command
                    or not all(isinstance(part, str) and part for part in command)
                    or not isinstance(patterns, list) or not patterns
                    or not all(isinstance(pattern, str) and pattern for pattern in patterns)
                    or type(timeout) is not int or timeout < 1):
                raise WorkflowError("Expected command, optional include_globs, and positive timeout_seconds")
            record.update(command=command, include_globs=patterns)
            directory = out / str(len(records))
            directory.mkdir(parents=True, exist_ok=True)
            sides = {}
            for side in ("baseline", "target"):
                side_record = record["runs"][side] = {}
                try:
                    raw, files = _invoke(snapshot, scope, check, side, directory, side_record)
                    mapping = _renames(snapshot) if side == "baseline" else {}
                    sides[side] = _diagnostics(raw, schema, files, mapping)
                except subprocess.TimeoutExpired:
                    side_record["error"] = f"Checker timed out after {timeout}s"
                except jsonschema.ValidationError as exc:
                    location = ".".join(map(str, exc.absolute_path)) or "output"
                    side_record["error"] = f"Invalid checker JSON at {location} ({exc.validator})"
                except (WorkflowError, OSError, ValueError, RuntimeError) as exc:
                    side_record["error"] = str(exc)
            if len(sides) != 2:
                raise WorkflowError("; ".join(f"{side}: {item['error']}" for side, item in record["runs"].items()
                                              if "error" in item))
            if scope["base"] and git(snapshot, "rev-parse", "HEAD^{tree}").decode().strip() == scope["tree"]:
                if sides["baseline"] != sides["target"]:
                    raise WorkflowError("Checker returned different diagnostics for identical input trees")
            findings = _compare(sides["baseline"], sides["target"], mode)
            record["violations"] = findings
            if not any(item["change"] != "existing" for item in findings):
                record["status"] = "PASS"
        except WorkflowError as exc:
            record["error"] = str(exc)
        record["duration_seconds"] = round(time.monotonic() - started, 3)
    return {"status": "BLOCKED" if any(item["status"] == "BLOCKED" for item in records) else "PASS",
            "checks": records}


def blockers(automatic: dict) -> list[str]:
    problems = []
    if automatic.get("error"):
        problems.append("Structure checks: " + automatic["error"])
    for check in automatic["checks"]:
        if check.get("error"):
            problems.append(f"Structure check {check['id']}: {check['error']}")
        for item in check["violations"]:
            if item["change"] != "existing":
                problems.append(f"Structure check {check['id']}: {item['change']} {item['rule_id']} at {item['path']}")
    return problems
