"""Collect local contract evidence and enforce a scoped Claude Code preflight."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys
from tempfile import NamedTemporaryFile, TemporaryDirectory
from uuid import uuid4


CATEGORIES = ("caller", "test", "signed", "manual", "deployment", "mapping")
ARCHIVES = tuple(f":(glob,icase)**/{directory}/**" for directory in ("approval", "acceptance", "signed", "signoff"))
EDIT_TOOLS = {"Edit": "file_path", "Write": "file_path", "NotebookEdit": "notebook_path"}
MAX_FILES = 4
MAX_BYTES = 256 * 1024


def git(repo, *args, no_match=False):
    result = subprocess.run(
        ["git", "--no-optional-locks", *args], cwd=repo, capture_output=True, timeout=12,
        env={**os.environ, "GIT_NO_LAZY_FETCH": "1", "GIT_TERMINAL_PROMPT": "0"},
    )
    if result.returncode and not (no_match and result.returncode == 1):
        raise ValueError(f"git {args[0]} failed: {os.fsdecode(result.stderr).strip()}")
    return result.stdout


def project(cwd):
    return Path(os.fsdecode(git(cwd, "rev-parse", "--show-toplevel")).rstrip("\n")).resolve()


def relative(repo, path):
    absolute = (repo / path).resolve()
    if not absolute.is_relative_to(repo) or absolute == repo:
        raise ValueError(f"expected a file inside the project: {path}")
    return absolute.relative_to(repo).as_posix()


def category(path):
    p = Path(path.lower())
    words = set(re.findall(r"[a-z]+", p.as_posix()))
    if words & {"approval", "acceptance", "signed", "signoff"}:
        return "signed"
    if words & {"test", "tests", "spec"} or p.stem.endswith(("test", "tests")):
        return "test"
    if p.suffix in {".csv", ".json", ".yaml", ".yml", ".toml", ".ini", ".properties"}:
        if words & {"channel", "channels", "mapping", "versions", "matrix"}:
            return "mapping"
        if words & {"prod", "production", "deploy", "deployment", "sites"}:
            return "deployment"
    if p.suffix in {".md", ".rst", ".adoc"} and words & {"docs", "manual", "contract", "integration", "api", "qa"}:
        return "manual"
    return "caller"


def read_lines(repo, path, commit=None):
    if commit:
        object_name = f"{commit}:{path}"
        if git(repo, "cat-file", "-t", object_name) != b"blob\n":
            return []
        if int(git(repo, "cat-file", "-s", object_name)) > MAX_BYTES:
            return []
        data = git(repo, "cat-file", "blob", object_name)
    else:
        file = repo / path
        if file.resolve() != file or not file.is_file():
            return []
        with file.open("rb") as stream:
            data = stream.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES or b"\0" in data:
        return []
    return data.decode("utf-8", errors="replace").split("\n")


def archive_paths(repo, head):
    deleted_in = git(repo, "log", "--first-parent", "-12", "--format=%H %P", "--diff-filter=D", head, "--", *ARCHIVES)
    for entry in deleted_in.decode().splitlines():
        commit, *parents = entry.split()
        if not parents:
            continue
        parent = parents[0]
        paths = git(repo, "diff", "--name-only", "-z", "--diff-filter=D", parent, commit, "--", *ARCHIVES)
        for path in filter(None, paths.split(b"\0")):
            yield os.fsdecode(path), parent


def explicit_sources(repo, head, entries):
    for entry in entries:
        kind, separator, location = entry.partition("=")
        path, colon, line = location.rpartition(":")
        if not separator or kind not in CATEGORIES or not colon or not line.isdecimal() or int(line) < 1:
            raise ValueError("expected --source CATEGORY=PATH:LINE or CATEGORY=COMMIT:PATH:LINE")
        commit = None
        revision, separator, name = path.partition(":")
        if separator and re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", revision):
            if git(repo, "merge-base", revision, head, no_match=True).strip() != revision.encode():
                raise ValueError("historical source is not an ancestor of HEAD")
            commit, path = revision, name
            if Path(path).is_absolute() or ".." in Path(path).parts:
                raise ValueError("historical path must be repository-relative")
        else:
            path = relative(repo, path)
        yield kind, path, commit, int(line)


def fingerprint(repo, path):
    file = repo / path
    if not file.exists():
        return None
    with file.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def collect(repo, paths, symbols, sources=()):
    targets = {path: fingerprint(repo, path) for path in sorted({relative(repo, path) for path in paths})}
    head = git(repo, "rev-parse", "HEAD").decode().strip()
    symbols = list(dict.fromkeys(symbols or [Path(p).stem for p in targets]))
    output = git(repo, "grep", "-n", "-z", "-I", "-F", "-w", "-m", "12", "--untracked",
                 *(arg for symbol in symbols for arg in ("-e", symbol)), "--", no_match=True)
    matches = {}
    for path, line in re.findall(rb"([^\0]+)\0(\d+)\0[^\n]*\n", output):
        matches.setdefault(os.fsdecode(path), []).append(int(line))

    candidates = {key: [] for key in CATEGORIES}
    current = git(repo, "ls-files", "-z", "--cached", "--others", "--exclude-standard")
    for name in dict.fromkeys(os.fsdecode(p) for p in current.split(b"\0") if p):
        kind = category(name)
        if name in targets or (name not in matches and kind in {"caller", "test"}):
            continue
        candidates[kind].append((name, None))
    candidates["signed"].extend(archive_paths(repo, head))
    explicit = {kind: [] for kind in CATEGORIES}
    for kind, path, commit, line in explicit_sources(repo, head, sources):
        explicit[kind].append((path, commit, line))
    evidence = {}
    for kind, paths_found in candidates.items():
        paths_found.sort(key=lambda item: (item[0] not in matches, kind == "signed" and item[1] is None))
        locations = explicit[kind] + [(path, commit, None) for path, commit in paths_found[:MAX_FILES]]
        excerpts = []
        for path, commit, anchor in dict.fromkeys(locations):
            lines = read_lines(repo, path, commit)
            if anchor and (anchor > len(lines) or not lines[anchor - 1].strip()):
                raise ValueError(f"source line is blank or unavailable: {path}:{anchor}")
            if not any(line.strip() for line in lines):
                continue
            anchors = [anchor] if anchor else matches.get(path, [])
            if commit and not anchor:
                anchors = [n for n, line in enumerate(lines, 1) if any(s in line for s in symbols)]
            last = 0
            count = 0
            for match in anchors or [1]:
                if match <= last:
                    continue
                first = max(last + 1, match - 3)
                last = first + 19
                excerpts.append({"id": f"{kind}-{len(excerpts) + 1}", "path": path, "commit": commit,
                                 "line": first, "text": [line[:360] for line in lines[first - 1:last]]})
                count += 1
                if count == 3:
                    break
        evidence[kind] = {"candidates": excerpts, "paths_found": len(paths_found)}
    history = git(repo, "--literal-pathspecs", "log", "-8", "--format=%H %s", head, "--", *targets)
    return {"packet_id": uuid4().hex, "head": head, "targets": targets, "symbols": symbols, "evidence": evidence,
            "shallow": git(repo, "rev-parse", "--is-shallow-repository").strip() == b"true",
            "path_history": os.fsdecode(history).splitlines()}


def state_path(repo, session):
    if not isinstance(session, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,128}", session):
        raise ValueError("missing or invalid preflight session ID")
    directory = os.fsdecode(git(repo, "rev-parse", "--git-path", "nomi-code-taste")).rstrip("\n")
    return repo / directory / session


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as stream:
        temporary = Path(stream.name)
        try:
            json.dump(value, stream, ensure_ascii=True)
            stream.close()
            temporary.replace(path)
        finally:
            temporary.unlink(missing_ok=True)


def required_text(value, field):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"provide a non-empty {field}")


def decide(repo, packet, decision):
    if decision.get("packet_id") != packet["packet_id"]:
        raise ValueError("decision refers to a different evidence packet")
    if packet["head"] != git(repo, "rev-parse", "HEAD").decode().strip() or any(
        fingerprint(repo, path) != digest for path, digest in packet["targets"].items()
    ):
        raise ValueError("HEAD or an edit target changed; collect a fresh evidence packet")
    status = decision["status"]
    if status == "mechanical":
        if any(Path(path).suffix != ".py" or digest is None for path, digest in packet["targets"].items()):
            raise ValueError("mechanical mode only supports existing Python files")
        return status
    if status not in {"ready", "conflict", "blocked_gap"}:
        raise ValueError("status must be ready, conflict, blocked_gap or mechanical")
    for field in ("entrypoint", "input", "before", "after", "reason"):
        required_text(decision.get(field), field)
    entrypoint = decision["entrypoint"]
    if entrypoint not in packet["symbols"]:
        raise ValueError("collect evidence using the decision's entrypoint as a search symbol")
    verify = decision["verify"]
    for field in ("action", "expected"):
        required_text(verify.get(field), f"verification {field}")
    reviews = decision["reviews"]
    if set(reviews) != set(CATEGORIES):
        raise ValueError("review each of the six evidence categories")
    cited = set()
    anchors = []
    reason_cited = False
    entrypoint_cited = False
    for kind, review in reviews.items():
        required_text(review["fact"], f"{kind} fact or gap")
        refs = {item["id"]: item for item in packet["evidence"][kind]["candidates"]}
        if "refs" not in review:
            required_text(review.get("gap"), f"{kind} search gap or reason for excluding candidates")
            continue
        if not isinstance(review["refs"], list) or not review["refs"]:
            raise ValueError(f"provide references for {kind}, or record a gap")
        for citation in review["refs"]:
            ref = refs[citation["id"]]
            line = citation["line"]
            if type(line) is not int or not 0 <= line - ref["line"] < len(ref["text"]):
                raise ValueError(f"line is outside the cited excerpt: {citation}")
            quote = ref["text"][line - ref["line"]]
            current = read_lines(repo, ref["path"], ref["commit"])
            if not quote.strip() or line > len(current) or current[line - 1][:360] != quote:
                raise ValueError(f"citation is blank or stale: {citation}")
            anchor = citation.get("anchor")
            required_text(anchor, f"{kind} citation anchor")
            if not re.search(rf"(?<!\w){re.escape(anchor)}(?!\w)", quote):
                raise ValueError(f"citation does not contain its contract anchor: {anchor}")
            if kind in {"caller", "test", "signed", "manual"} and anchor == entrypoint:
                entrypoint_cited = True
            if decision.get("reason_ref") == {"id": ref["id"], "line": line}:
                reason_cited = True
            anchors.append((anchor, quote))
            cited.add((ref["path"], ref["commit"], line))
    linked = {entrypoint}
    while anchors:
        reachable = re.compile(r"(?<!\w)(?:" + "|".join(re.escape(text) for text in sorted(linked)) + r")(?!\w)")
        pending = []
        for anchor, quote in anchors:
            if reachable.search(quote):
                linked.add(anchor)
            else:
                pending.append((anchor, quote))
        if len(pending) == len(anchors):
            raise ValueError(f"citation anchor is disconnected from the entrypoint: {pending[0][0]}")
        anchors = pending
    if status == "conflict" and len(cited) < 2:
        raise ValueError("cite both sources of the conflict")
    if status == "ready":
        if not entrypoint_cited:
            raise ValueError("cite a caller, test, signed source or manual line naming the entrypoint, or record blocked_gap")
        if not reason_cited:
            raise ValueError("reason_ref must identify a reviewed citation supporting the reason")
        if not re.search(rf"(?<!\w){re.escape(entrypoint)}(?!\w)", verify["action"]):
            raise ValueError("verification action must identify how it exercises the entrypoint")
    return status


def check_mechanical(tool, inputs, file):
    # Compare the proposed content on every call, including after the first edit.
    if tool != "Write" or file.stat().st_size > MAX_BYTES:
        raise ValueError("mechanical mode requires Write with the full content of a small Python file")
    original = file.read_bytes()
    proposed = inputs["content"].encode("utf-8")
    if not original.endswith(b"\n") or not proposed.endswith(b"\n") or original.rstrip(b"\n") != proposed.rstrip(b"\n"):
        raise ValueError("mechanical mode permits only extra blank LF lines at the end of a Python file")
    try:
        compile(original, str(file), "exec", dont_inherit=True)
        compile(proposed, str(file), "exec", dont_inherit=True)
    except SyntaxError as error:
        raise ValueError("mechanical mode requires valid Python before and after") from error


def shell_hook(repo, payload):
    inputs = payload["tool_input"]
    command = inputs["command"]
    script = Path(__file__).resolve()
    cwd = Path(payload["cwd"])
    try:
        args = shlex.split(command)
    except ValueError:
        args = []
    if (len(args) >= 4 and args[:2] == ["python3", "-I"] and (cwd / args[2]).resolve() == script
            and args[3] in {"collect", "decide"}):
        # Requote parsed arguments so redirects, substitutions and command chains cannot execute here.
        argv = [sys.executable, "-I", str(script), "--repo", str(repo), *args[3:]]
    else:
        if sys.platform != "darwin" or not Path("/usr/bin/sandbox-exec").is_file():
            raise ValueError("Bash requires the macOS read-only sandbox; use Read/Glob/Grep or run checks externally")
        argv = [sys.executable, "-I", str(script), "shell", "--", command]
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse",
                      "updatedInput": {**inputs, "command": shlex.join(argv)}}}))


def read_only_shell(command):
    with TemporaryDirectory(prefix="nomi-shell-") as directory:
        scratch = str(Path(directory).resolve())
        profile = (f'(version 1) (allow default) (deny file-write*) '
                   f'(allow file-write* (subpath {json.dumps(scratch)}) (literal "/dev/null"))')
        return subprocess.call(
            ["/usr/bin/sandbox-exec", "-p", profile, "/bin/bash", "-c", command],
            env={**os.environ, "TMPDIR": scratch, "PYTHONDONTWRITEBYTECODE": "1"},
        )


def hook(payload):
    repo = project(os.environ.get("CLAUDE_PROJECT_DIR") or payload["cwd"])
    state = state_path(repo, payload["session_id"])
    turn = state.with_suffix(".turn")
    if payload["hook_event_name"] == "UserPromptSubmit":
        save(turn, uuid4().hex)
        return
    tool = payload["tool_name"]
    if tool == "Bash":
        shell_hook(repo, payload)
        return
    if tool not in EDIT_TOOLS:
        raise ValueError(f"{tool} cannot edit this project through the preflight; use Edit, Write or NotebookEdit")
    field = EDIT_TOOLS[tool]
    path = Path(payload["cwd"]) / payload["tool_input"][field]
    if not path.resolve().is_relative_to(repo):
        return
    target = relative(repo, path)
    record = json.loads(state.read_text()) if state.exists() else {}
    current_turn = json.loads(turn.read_text()) if turn.exists() else None
    packet = record.get("packet", {})
    if current_turn and current_turn == record.get("turn"):
        if target in record.get("blocked", []):
            raise ValueError(f"{target} has a recorded contract conflict or blocking gap; resolve it before editing")
        if target in packet["targets"] and record.get("status") in {"ready", "mechanical"}:
            if packet["head"] != git(repo, "rev-parse", "HEAD").decode().strip():
                raise ValueError("HEAD changed; collect a fresh evidence packet")
            marker = state.with_suffix(".edits") / hashlib.sha256(os.fsencode(target)).hexdigest()
            first_edit = not marker.exists() or json.loads(marker.read_text()) != packet["packet_id"]
            if first_edit:
                decide(repo, {**packet, "targets": {target: packet["targets"][target]}}, record["decision"])
            if record["status"] == "mechanical":
                check_mechanical(tool, payload["tool_input"], repo / target)
            if first_edit:
                save(marker, packet["packet_id"])
            return
    command = shlex.join(["python3", "-I", str(Path(__file__).resolve()), "collect",
                          "--session", payload["session_id"], "--", target])
    raise ValueError(f"{target} needs an approved preflight for this turn. Run {command} (add --symbol before -- for a targeted search), then submit the evidence decision.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", default=".")
    commands = parser.add_subparsers(dest="command", required=True)
    collect_parser = commands.add_parser("collect")
    collect_parser.add_argument("--symbol", action="append")
    collect_parser.add_argument("--source", action="append", default=[])
    collect_parser.add_argument("--session")
    collect_parser.add_argument("paths", nargs="+")
    decision_parser = commands.add_parser("decide")
    decision_parser.add_argument("--session", required=True)
    decision_parser.add_argument("--json")
    commands.add_parser("hook")
    commands.add_parser("shell").add_argument("shell_command")
    args = parser.parse_args()
    try:
        if args.command == "shell":
            return read_only_shell(args.shell_command)
        if args.command == "hook":
            hook(json.load(sys.stdin))
            return 0
        repo = project(args.repo)
        state = state_path(repo, args.session) if args.session else None
        turn = state.with_suffix(".turn") if state else None
        # A hook introduced mid-session can receive edits before the first prompt event.
        current_turn = json.loads(turn.read_text()) if turn and turn.exists() else None
        if args.command == "collect":
            if turn and current_turn is None:
                raise ValueError("start a new prompt with the preflight hook enabled")
            packet = collect(repo, args.paths, args.symbol, args.source)
            if state:
                previous = json.loads(state.read_text()) if state.exists() else {}
                blocked = previous.get("blocked", []) if previous.get("turn") == current_turn else []
                if set(packet["targets"]).intersection(blocked):
                    raise ValueError("a recorded conflict or blocking gap covers these files; resume in a new user turn")
                save(state, {"turn": current_turn, "packet": packet, "blocked": blocked})
            print(json.dumps(packet, indent=2, ensure_ascii=True))
        else:
            record = json.loads(state.read_text())
            if current_turn is None or record["turn"] != current_turn:
                raise ValueError("collect evidence in the current turn before deciding")
            packet = record["packet"]
            if set(packet["targets"]).intersection(record["blocked"]):
                raise ValueError("a recorded conflict or blocking gap covers these files; resume in a new user turn")
            decision = json.loads(args.json) if args.json is not None else json.load(sys.stdin)
            status = decide(repo, packet, decision)
            if status in {"conflict", "blocked_gap"}:
                record["blocked"].extend(packet["targets"])
            save(state, {**record, "status": status, "decision": decision})
            print(status)
        return 0
    except (OSError, ValueError, KeyError, TypeError, subprocess.TimeoutExpired) as error:
        print(f"Code Taste preflight: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
