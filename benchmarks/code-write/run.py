"""Prepare one historical fixture and capture a fresh Codex coding session."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE.parent / "cr85"))
from project import build, git

INPUT = "7a8d958"
PROMPTS = {
    "java1": "修复设备升级后，生产换卷时剩余字节未进入新卷的问题，并补回归测试。",
    "csharp1": "修复生产分拨流程中，创建后被放弃的批处理计划仍会查询登记处件数的问题。保留正常批处理行为，并补回归测试。",
}


def prepare(case, folder, snapshot):
    repo = folder / "repo"
    if snapshot:
        frozen = json.loads((HERE.parent / "cr85/lock.json").read_text())["cases"][case]
        if (git(snapshot, "rev-parse", "HEAD").decode().strip() != frozen["head"]
                or git(snapshot, "write-tree").decode().strip() != frozen["tree"]
                or git(snapshot, "diff", "--name-only")
                or git(snapshot, "ls-files", "--others", "--exclude-standard")):
            raise ValueError("Snapshot must match the frozen Phase 8.5 baseline and index")
        if (snapshot / ".git/objects/info/alternates").exists():
            raise ValueError("Provide a standalone snapshot without Git object alternates")
        shutil.copytree(snapshot, repo, symlinks=True)
    else:
        build(case, repo)
    inputs = ["AGENTS.md", *git(ROOT, "ls-tree", "-r", "--name-only", INPUT,
                                "--", "skills/code-taste").decode().splitlines()]
    for name in inputs:
        path = repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(git(ROOT, "show", f"{INPUT}:{name}"))
    discovery = repo / ".agents/skills"
    discovery.mkdir(parents=True)
    (discovery / "code-taste").symlink_to("../../skills/code-taste", target_is_directory=True)
    git(repo, "add", "AGENTS.md", "skills/code-taste", ".agents/skills/code-taste")
    git(repo, "commit", "-qm", "Install Code Taste and pin the coding baseline")
    (folder / "prompt.txt").write_text(PROMPTS[case] + "\n")
    (folder / "baseline.txt").write_bytes(git(repo, "rev-parse", "HEAD"))
    assert not git(repo, "status", "--porcelain")


def session(folder):
    repo = folder / "repo"
    baseline = (folder / "baseline.txt").read_text().strip()
    if git(repo, "status", "--porcelain") or git(repo, "rev-parse", "HEAD").decode().strip() != baseline:
        raise ValueError("Start the session from the recorded clean baseline")
    cli = shutil.which("codex")
    if not cli:
        raise RuntimeError("codex CLI is required")
    command = [cli, "-a", "never", "exec", "--ignore-user-config", "--ephemeral",
               "--no-subagents", "--web-search", "disabled", "--sandbox", "workspace-write",
               "--cd", str(repo), "--json", "-"]
    with (folder / "events.jsonl").open("xb") as events, (folder / "stderr.log").open("xb") as errors:
        result = subprocess.run(command, input=(folder / "prompt.txt").read_bytes(), stdout=events, stderr=errors)
    (folder / "changes.patch").write_bytes(git(repo, "diff", "--binary", baseline))
    (folder / "status.txt").write_bytes(git(repo, "status", "--porcelain", "--untracked-files=all"))
    (folder / "run.json").write_text(json.dumps({
        "exit_code": result.returncode,
        "codex_version": subprocess.check_output([cli, "--version"], text=True).strip(),
        "args": command[1:],
        "final_head": git(repo, "rev-parse", "HEAD").decode().strip(),
    }, ensure_ascii=False, indent=2) + "\n")
    return result.returncode


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=("prepare", "session"))
    parser.add_argument("case", choices=PROMPTS)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--snapshot", type=Path, help="Standalone Phase 8.5 fixture repository")
    args = parser.parse_args()
    folder = args.folder.resolve()
    if args.step == "prepare":
        prepare(args.case, folder, args.snapshot)
    else:
        raise SystemExit(session(folder))
