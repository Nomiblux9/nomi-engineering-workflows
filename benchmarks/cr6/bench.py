"""Run from repository root with PYTHONPATH=src. Only temporary Git repositories are modified."""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import jsonschema
from nomi_engineering_workflows.adapters import AgentResponse
from nomi_engineering_workflows.engine import run_review

BASE = Path(__file__).resolve().parent
ROOT = BASE.parents[1]
OUT = BASE / "results"
LANGS = ("java", "csharp")
ARMS = ("off", "on")


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def save(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf8")


def lock():
    paths = [BASE / "protocol.md", ROOT / "skills/code-taste/SKILL.md"]
    for folder in [BASE / k for k in LANGS] + [ROOT / "skills/code-taste/references",
                  ROOT / "workflows/code-review", ROOT / "src/nomi_engineering_workflows"]:
        paths.extend(p for p in folder.rglob("*") if p.suffix in {".java", ".cs", ".json", ".md", ".py", ".yaml"})
    return {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(paths)}


def packet(req, path):
    diff = subprocess.check_output(["git", "diff", "--cached"], cwd=req.cwd, text=True)
    src = []
    for p in sorted(req.cwd.iterdir()):
        if p.suffix in (".cs", ".java"):
            lines = [f"{n:3} {line}" for n, line in enumerate(p.read_text().splitlines(), 1)]
            src.append(p.name + "\n" + "\n".join(lines))
    prompt = req.prompt.replace(str(req.run_dir), "<run>")
    path.write_text("\n\n".join([prompt, json.dumps(req.schema, ensure_ascii=False), diff, *src]), encoding="utf8")


class Bridge:
    name = "codex"

    def __init__(self, folder, lang, phase):
        self.folder, self.lang, self.phase = folder, lang, phase

    def invoke(self, req):
        phase = "review" if req.step_id == "semantic_review" else "verify"
        prefix = self.folder / f"{self.lang}-{phase}"
        if self.phase == phase:
            packet(req, prefix.with_suffix(".txt"))
            data = {"findings": []} if phase == "review" else {"verifications": []}
        else:
            data = read(prefix.with_suffix(".json"))
        jsonschema.validate(data, req.schema)
        return AgentResponse(data, json.dumps(data))


def run(folder, arm, lang, phase, *, control=False):
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        repo = tmp / "repo"
        shutil.copytree(BASE / lang / "before", repo)
        shutil.copy(BASE / lang / "CONTRACT.md", repo)
        def git(*args):
            subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True,
                           env={**os.environ, "GIT_AUTHOR_DATE": "2026-01-01T00:00:00Z",
                                "GIT_COMMITTER_DATE": "2026-01-01T00:00:00Z"})
        git("init", "-q")
        git("add", ".")
        git("-c", "user.name=Fixture", "-c", "user.email=fixture@invalid", "commit", "--no-gpg-sign", "-m", "before")
        for p in repo.glob("*.java" if lang == "java" else "*.cs"):
            p.unlink()
        target = BASE / "controls" / lang if control else BASE / lang / "after"
        shutil.copytree(target, repo, dirs_exist_ok=True)
        git("add", "-A")
        profile = tmp / "profile.json"
        check = "from pathlib import Path; assert all(p.read_text().strip() for p in Path().glob('*') if p.is_file())"
        save(profile, {"name": "cr6", "context_file": "CONTRACT.md",
                       "gates": {"deterministic": {"command": [sys.executable, "-c", check]}}})
        review, _, _ = run_review("code-review", repo, profile, tmp / "out",
                                   adapter=Bridge(folder, lang, phase), taste=arm == "on", mode="staged")
        adv = review["advisory"]
        if review["verdict"] != "PASS" or any(r["status"] == "ERROR" for r in adv["steps"].values()):
            raise ValueError((review["verdict"], adv["steps"]))
        if phase == "replay":
            return {"tree": review["scope"]["tree"], "gate": review["verdict"], "taste": adv["taste"],
                    "status": adv["status"], "findings": adv["findings"]}


def main():
    phase = sys.argv[1]
    if phase not in {"freeze", "review", "verify", "replay"}:
        raise SystemExit("Use freeze, review DIR, verify DIR or replay")
    if phase == "freeze":
        assert not (BASE / "lock.json").exists()
        save(BASE / "lock.json", lock())
        return
    assert lock() == read(BASE / "lock.json"), "Frozen inputs changed"
    for arm in ARMS:
        folder = (OUT if phase == "replay" else Path(sys.argv[2])) / arm
        folder.mkdir(exist_ok=True, parents=True)
        for lang in LANGS:
            result = run(folder, arm, lang, phase)
            if result:
                save(folder / f"{lang}-final.json", result)


if __name__ == "__main__":
    main()
