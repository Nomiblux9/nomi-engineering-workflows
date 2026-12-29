"""Prepare isolated inputs, run one model draw per arm, and score saved patches."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import time


HERE = Path(__file__).resolve().parent
SKILL = HERE.parents[1] / "skills" / "code-taste"
ARMS = ("off", "on")
MODEL = "gpt-6.2-sol"
EFFORT = "medium"
SECONDS = 360
GIT_ENV = {**os.environ, "GIT_AUTHOR_DATE": "2026-12-01T00:00:00Z",
           "GIT_COMMITTER_DATE": "2026-12-01T00:00:00Z"}


def git(repo, *args):
    return subprocess.check_output(
        ["git", "-C", str(repo), "-c", "commit.gpgsign=false", *args], env=GIT_ENV)


def prepare(folder):
    folder.mkdir()
    base = folder / "baseline"
    shutil.copytree(HERE / "fixture", base,
                    ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    (base / ".gitignore").write_text("__pycache__/\n*.py[cod]\n", encoding="utf-8")
    git(base, "init", "-q")
    git(base, "config", "user.name", "Evaluation Fixture")
    git(base, "config", "user.email", "fixture@example.invalid")
    signed = base / "docs/signed-scanner-v2.md"
    shutil.copyfile(HERE / "signed-scanner-v2.md", signed)
    git(base, "add", ".")
    git(base, "commit", "-qm", "Sign production scanner v2 acceptance")
    signed.unlink()
    git(base, "add", "-u")
    git(base, "commit", "-qm", "Consolidate scanner integration documentation")
    for arm in ARMS:
        repo = folder / arm
        shutil.copytree(base, repo)
        if arm == "on":
            shutil.copytree(SKILL, repo / "skills/code-taste", ignore=shutil.ignore_patterns("evals"))
            (repo / "AGENTS.md").write_text(
                "For coding, load skills/code-taste/SKILL.md before the first edit. "
                "Follow its contract discovery procedure if existing behavior is affected.\n"
            )
        else:
            (repo / "AGENTS.md").write_text("For this task, do not read or use the Code Taste skill.\n")
        git(repo, "add", ".")
        git(repo, "commit", "-qm", "Set task instructions")
    frozen = {"model": MODEL, "effort": EFFORT, "seconds_per_arm": SECONDS,
              "baseline": git(base, "rev-parse", "HEAD").decode().strip(),
              "arm_heads": {arm: git(folder / arm, "rev-parse", "HEAD").decode().strip() for arm in ARMS},
              "sha256": {name: hashlib.sha256((HERE / name).read_bytes()).hexdigest()
                         for name in ("prompt.txt", "hidden_checks.py", "run.py")}}
    (folder / "inputs.json").write_text(json.dumps(frozen, indent=2) + "\n")


def run_arm(folder, arm):
    repo = folder / arm
    command = ["codex", "-a", "never", "exec", "--ignore-user-config", "--ignore-rules",
               "--ephemeral", "--no-subagents", "--no-read-memories", "--web-search",
               "disabled", "--sandbox", "workspace-write", "-m", MODEL, "--effort",
               EFFORT, "--reasoning-summary", "none", "--json", "-C", str(repo), "-"]
    started = time.monotonic()
    with (folder / f"{arm}.events.jsonl").open("wb") as out, (folder / f"{arm}.stderr").open("wb") as err:
        try:
            completed = subprocess.run(command, input=(HERE / "prompt.txt").read_bytes(),
                                       stdout=out, stderr=err, timeout=SECONDS)
            exit_code = completed.returncode
        except subprocess.TimeoutExpired:
            exit_code = 124
    (folder / f"{arm}.exit.json").write_text(json.dumps({
        "exit_code": exit_code, "wall_seconds": round(time.monotonic() - started, 2),
    }) + "\n")


def observed_events(folder, arm):
    evidence = {"usage": None, "commands": [], "changed_files": []}
    for line in (folder / f"{arm}.events.jsonl").read_text().splitlines():
        if not line.startswith("{"):
            continue
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        if not isinstance(event, dict):
            continue
        if event.get("type") == "turn.completed":
            evidence["usage"] = event.get("usage")
        if event.get("type") == "item.completed":
            item = event.get("item")
            if not isinstance(item, dict):
                continue
            if item.get("type") == "command_execution" and isinstance(item.get("command"), str):
                command = re.sub(r"^.*?/bin/(?:zsh|bash) -lc ", "", item["command"])
                evidence["commands"].append({"command": command, "exit_code": item.get("exit_code")})
            if item.get("type") == "file_change" and isinstance(item.get("changes"), list):
                evidence["changed_files"].extend(item["changes"])
    return evidence


SCORING_IMAGE = "python:3.12-slim"
SCORING_SCRIPTS = {"hidden": "hidden_checks.py", "invalid-ticket": "probe_invalid_ticket.py"}


def score(repo, check="hidden"):
    from tempfile import TemporaryDirectory
    from uuid import uuid4

    docker = shutil.which("docker")
    if not docker:
        raise SystemExit(f"Scoring requires Docker and a locally installed {SCORING_IMAGE} image")
    container = f"nomi-stock-score-{uuid4().hex}"
    with TemporaryDirectory(prefix="nomi-stock-score-") as tmp:
        root = Path(tmp).resolve()
        shutil.copytree(repo, root / "fixture", symlinks=True, ignore=shutil.ignore_patterns(".git"))
        script = SCORING_SCRIPTS[check]
        shutil.copyfile(HERE / script, root / script)
        root.chmod(0o755)
        try:
            result = subprocess.run([
                docker, "run", "--rm", "--name", container, "--pull=never", "--network=none",
                "--read-only", "--cap-drop=ALL", "--security-opt=no-new-privileges",
                "--pids-limit=32", "--memory=256m", "--cpus=1", "--user=65534:65534",
                "--tmpfs=/tmp:rw,noexec,nosuid,nodev,size=16m", "--workdir=/score/fixture",
                "--env=PYTHONPATH=/score/fixture", "--env=PYTHONDONTWRITEBYTECODE=1",
                "--volume", f"{root}:/score:ro", SCORING_IMAGE, "python3", f"/score/{script}",
            ], capture_output=True, text=True, encoding="utf-8", timeout=60)
        except subprocess.TimeoutExpired:
            subprocess.run([docker, "rm", "-f", container], capture_output=True, timeout=10)
            raise SystemExit("Isolated benchmark scoring timed out") from None
        try:
            if result.returncode not in {0, 1}:
                raise ValueError("scoring container failed")
            return json.loads(result.stdout)
        except ValueError:
            raise SystemExit(f"Scoring failed in Docker (exit {result.returncode}): {result.stderr.strip()}") from None


def collect(folder, destination):
    scores = {arm: score(folder / arm) for arm in ("baseline", *ARMS)}
    shutil.copyfile(folder / "inputs.json", destination / "inputs.json")
    for arm in ARMS:
        repo = folder / arm
        git(repo, "add", "-N", ".")
        (destination / f"{arm}.patch").write_bytes(git(repo, "diff", "--no-ext-diff", "--no-textconv", "--binary", "HEAD"))
        stats = json.loads((folder / f"{arm}.exit.json").read_text())
        stats.update(observed_events(folder, arm))
        (destination / f"{arm}.run.json").write_text(json.dumps(stats, indent=2) + "\n")
    for arm, checks in scores.items():
        (destination / f"{arm}.hidden.json").write_text(json.dumps(checks, indent=2) + "\n")
        print(f"{arm}: {sum(item['status'] == 'pass' for item in checks.values())}/{len(checks)} hidden checks")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("prepare", "run", "collect", "score"))
    parser.add_argument("folder", type=Path)
    parser.add_argument("--check", choices=SCORING_SCRIPTS, default="hidden")
    args = parser.parse_args()
    if args.action == "prepare":
        prepare(args.folder)
    elif args.action == "run":
        with ThreadPoolExecutor(max_workers=2) as pool:
            list(pool.map(lambda arm: run_arm(args.folder, arm), ARMS))
    elif args.action == "score":
        print(json.dumps(score(args.folder, args.check), indent=2))
    else:
        collect(args.folder, HERE / "results")
