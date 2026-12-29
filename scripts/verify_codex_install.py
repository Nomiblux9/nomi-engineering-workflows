"""Exercise checkout and candidate installs using a local fake Codex CLI."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

FAKE = '''
import json
import os
from pathlib import Path
import sys

if '--version' in sys.argv:
    print('codex-cli fixture')
    raise SystemExit()

assert '--ephemeral' in sys.argv and 'read-only' in sys.argv
assert '--no-subagents' in sys.argv and 'shell_tool' in sys.argv and 'unified_exec' in sys.argv
prompt = sys.stdin.read()
if 'Candidate findings to verify' in prompt:
    stage, data = 'verify', {'verifications': [{
        'finding_index': 0, 'status': 'confirmed', 'method': 'code-trace',
        'rationale': 'The changed comparison accepts 400',
        'contract': {'basis': 'project', 'source': 'index:CONTRACT.md', 'line': 1,
                     'quote': 'Only server errors may be retried.',
                     'requirement': 'Reject retries for 4xx', 'trigger': '400',
                     'observed': 'True', 'countercheck': 'A 400 is a client error.'},
    }]}
elif '### Pinned structure input' in prompt:
    stage, data = 'semantic', {
        'findings': [{
            'rule_id': 'RETRY', 'severity': 'medium', 'category': 'bug',
            'file': 'transport.py', 'line': 2, 'title': 'Retries client errors',
            'evidence': {'example': '400'}, 'suggestion': 'Restore the lower bound 500.',
            'verification': {'method': 'agent-review', 'status': 'unverified'},
        }],
        'structure_review': {'coverage': 'fixture paths and symbols', 'findings': []},
    }
else:
    stage, data = 'semantic', {'findings': [{
        'rule_id': 'RETRY', 'severity': 'medium', 'category': 'bug',
        'file': 'transport.py', 'line': 2, 'title': 'Retries client errors',
        'evidence': {'example': '400'}, 'suggestion': 'Restore the lower bound 500.',
        'verification': {'method': 'agent-review', 'status': 'unverified'},
    }]}
with Path(os.environ['FIXTURE_CALLS']).open('a') as calls:
    calls.write(stage + '\\n')
if stage == os.environ.get('FIXTURE_FAIL'):
    print(json.dumps({'type': 'turn.failed', 'error': {'message': 'simulated quota failure'}}))
    raise SystemExit(1)
print(json.dumps({'type': 'thread.started', 'model': 'fixture-model'}))
data['evidence_status'] = 'complete'
print(json.dumps({'type': 'item.completed', 'item': {'type': 'agent_message', 'text': json.dumps(data)}}))
print(json.dumps({'type': 'turn.completed', 'usage': {'input_tokens': 10, 'output_tokens': 5}}))
'''


def run(args, **kwargs):
    result = subprocess.run(args, capture_output=True, encoding="utf-8", errors="replace", **kwargs)
    return result


def check(args, **kwargs):
    result = run(args, **kwargs)
    if result.returncode:
        raise RuntimeError(result.stdout + "\n" + result.stderr)
    return result.stdout


def git(root, *args):
    return check(["git", "-C", str(root), *args])


def fixture(root):
    root.mkdir()
    git(root, "init", "-q")
    (root / "CONTRACT.md").write_text("Only server errors may be retried.\n", encoding="utf-8")
    source = root / "transport.py"
    source.write_text("def retryable(status):\n    return 500 <= status < 600\n", encoding="utf-8")
    (root / ".nomi").mkdir()
    profile = root / ".nomi/code-review.yaml"
    profile.write_text(json.dumps({
        "name": "codex-fixture", "context_file": "CONTRACT.md",
        "gates": {"deterministic": {"command": [
            sys.executable, "-c", "from pathlib import Path; assert '400 <=' in Path('transport.py').read_text()",
        ]}},
    }), encoding="utf-8")
    git(root, "add", ".")
    git(root, "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
        "-c", "commit.gpgsign=false", "commit", "-qm", "baseline")
    source.write_text("def retryable(status):\n    return 400 <= status < 600\n", encoding="utf-8")
    git(root, "add", "transport.py")
    source.write_text(source.read_text() + "\n# unstaged\n", encoding="utf-8")


def verify(root: Path, source: Path, package: Path) -> None:
    fake = root / "fake.py"
    fake.write_text(FAKE, encoding="utf-8")
    launchers = root / "bin"
    launchers.mkdir()
    if os.name == "nt":
        shim = launchers / "codex.cmd"
        shim.write_text("@echo codex-cli fixture\n", encoding="utf-8")
    else:
        shim = launchers / "codex"
        shim.write_text("#!/bin/sh\nprintf 'codex-cli fixture\\n'\n", encoding="utf-8")
        shim.chmod(0o755)
    env = dict(os.environ, PATH=str(launchers) + os.pathsep + os.environ["PATH"],
               NOMI_WORKFLOWS_CODEX_COMMAND=json.dumps([sys.executable, str(fake)]),
               FIXTURE_CALLS=str(root / "calls.txt"))
    repo = root / "repo"
    fixture(repo)
    initial = git(repo, "status", "--porcelain")
    for label, installer in (("package", package), ("checkout", source / "install.py")):
        data, skills = root / label / "data directory", root / label / "skills"
        install = [sys.executable, str(installer), "--data-dir", str(data), "--skills-dir", str(skills)]
        check(install, env=env, cwd=root)
        skill = skills / "nomi-code-review/SKILL.md"
        command = json.loads(re.search(r"```json\n(.*?)\n```", skill.read_text(encoding="utf-8"), re.S)[1])
        output = check(command, env=env, cwd=repo)
        review_path = Path(next(line[8:] for line in output.splitlines() if line.startswith("review: ")))
        report_path = review_path.with_name("report.md")
        report = json.loads(review_path.read_text(encoding="utf-8"))
        assert report_path.is_file() and review_path.is_relative_to(data / "runs")
        assert report["scope"]["mode"] == "staged" and report["scope"]["staged_only_notice"]
        assert report["advisory"]["coverage"] == "COMPLETE"
        assert report["structure"]["advisory"]["usage"]["model"] == "fixture-model"
        assert report["advisory"]["findings"][0]["verification"]["status"] == "confirmed", report["advisory"]
        assert git(repo, "status", "--porcelain") == initial
        with open(env["FIXTURE_CALLS"], encoding="utf-8") as calls:
            assert calls.read().splitlines()[-2:] == ["semantic", "verify"]
        failed = root / label / "incomplete"
        result = check([*command, "--out", str(failed)], env=dict(env, FIXTURE_FAIL="verify"), cwd=repo)
        assert "INCOMPLETE" in result
        report = json.loads((failed / "review.json").read_text(encoding="utf-8"))
        assert report["verdict"] == "PASS" and report["advisory"]["coverage"] == "INCOMPLETE"
        assert report["advisory"]["findings"][0]["verification"]["status"] == "unverified"
        missing = run([*command, "--project", "missing.yaml"], env=env, cwd=repo)
        assert missing.returncode == 1 and "PROFILE_REQUIRED" in missing.stderr
        print(f"{label}: installation and complete/incomplete simulated reviews passed", flush=True)
    print(f"candidate sha256: {hashlib.sha256(package.read_bytes()).hexdigest()}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("package", type=Path)
    parser.add_argument("--work-dir", type=Path)
    args = parser.parse_args()
    source = Path(__file__).resolve().parents[1]
    if args.work_dir:
        args.work_dir.mkdir(parents=True, exist_ok=True)
        verify(args.work_dir.resolve(), source, args.package.resolve())
    else:
        with tempfile.TemporaryDirectory(prefix="nomi-acceptance-") as tmp:
            verify(Path(tmp).resolve(), source, args.package.resolve())
