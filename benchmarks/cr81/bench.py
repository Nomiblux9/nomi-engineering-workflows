"""Run from repository root with PYTHONPATH=src. Only temporary Git repositories are modified."""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from history import CASES, materialize

import jsonschema
from nomi_engineering_workflows.adapters import AgentResponse
from nomi_engineering_workflows.engine import run_review

BASE = Path(__file__).resolve().parent
ROOT = BASE.parents[1]
OUT = BASE / "results"
LANGS = ("java", "csharp")


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def save(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf8")

WORK = Path(os.getenv("CR81_WORK", "/private/tmp/nomi-cr81"))
PAIRS = [("java0","csharp2"), ("java1","csharp1"), ("java2","csharp0"),
         ("csharp1","java0"), ("csharp0","java1"), ("csharp2","java2")]


def digest(data):
    return hashlib.sha256(data).hexdigest()


def matrix(case):
    return CASES[case[:-1]]


def packet(req):
    diff = subprocess.check_output(["git", "diff", "--cached", "--no-color"], cwd=req.cwd, text=True)
    parts = [req.prompt.replace(str(req.run_dir), "<run>"), json.dumps(req.schema, ensure_ascii=False), diff]
    for p in sorted(req.cwd.iterdir()):
        if p.suffix in (".cs", ".java", ".md"):
            parts.append(p.name + "\n" + "\n".join(f"{i:3} {s}" for i,s in enumerate(p.read_text().splitlines(),1)))
    return "\n\n".join(parts)


class Bridge:
    name = "codex"

    def __init__(self, case, responses):
        self.responses = responses
        self.packets = {}
        self.fixed = {"findings": [
            dict(file=f,line=n,title=t,evidence=e,suggestion=s,taste_ids=ids,severity="medium",
                 category="bug",verification=dict(method="agent-review",status="unverified"))
            for f,n,t,e,s,ids in matrix(case)["items"]]}

    def invoke(self, req):
        stage = "review" if req.step_id == "semantic_review" else "verify"
        self.packets[stage] = packet(req)
        default = self.fixed if stage == "review" else {"verifications":[]}
        data = self.responses.get(stage, default)
        jsonschema.validate(data, req.schema)
        return AgentResponse(data, json.dumps(data))


def run(case, **responses):
    data = matrix(case)
    variant = data["variants"][int(case[-1])]
    context = "\n".join([
        "仅审查本次库升级对所附下游的接入兼容性。只评估调用方公开入口所返回的业务结果，不评估库对其他用户的通用正确性。",
        "下游签约以 Port.md 和 Acceptance 的适用版本为准，未选中的版本只作历史资料。上游测试和 API 说明描述库行为，不能解除接入义务。",
        "本次部署：" + variant[1] + "。"])
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        project = tmp / "fixture"
        materialize(case[:-1],project)
        repo = tmp / "repo"
        shutil.copytree(project / "before", repo)
        (repo / ".gitignore").write_text(".scratch/\n")

        def git(*args):
            subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True,
                           env={**os.environ, "GIT_AUTHOR_DATE": "2026-01-01T00:00:00Z",
                                "GIT_COMMITTER_DATE": "2026-01-01T00:00:00Z"})
        git("init", "-q")
        git("add", ".")
        git("-c", "user.name=Fixture", "-c", "user.email=fixture@invalid", "commit", "--no-gpg-sign", "-m", "before")
        # Rebuild the temporary index. Equal-size edits can share the stat cache.
        git("read-tree", "--empty")
        shutil.copytree(project / "after", repo, dirs_exist_ok=True)
        git("add", "-A")
        for p in (project / "after").iterdir():
            assert subprocess.check_output(["git","show",":"+p.name],cwd=repo) == p.read_bytes()
        changed = subprocess.check_output(["git","diff","--cached","--name-only"],cwd=repo,text=True)
        assert set(changed.splitlines()) == {item[0] for item in data["items"]}
        (repo / ".scratch").mkdir()
        (repo / ".scratch/context.md").write_text(context)
        profile = tmp / "profile.json"
        check = "from pathlib import Path; assert all(p.read_text().strip() for p in Path().glob('*') if p.is_file())"
        save(profile, {"name":"cr81", "context_file":".scratch/context.md",
                       "gates":{"deterministic":{"command":[sys.executable,"-c",check]}}})
        adapter = Bridge(case, responses)
        review, _, _ = run_review("code-review",repo,profile,tmp / "out",adapter=adapter,mode="staged")
        adv = review["advisory"]
        assert review["verdict"] == "PASS" and all(s["status"] != "ERROR" for s in adv["steps"].values()), adv["steps"]
        return adapter.packets, context, review


def location(role, i, j, archive=False):
    folder = (OUT if archive else WORK) / (role + str(i))
    folder.mkdir(parents=True,exist_ok=True)
    return folder / (str(j) + (".json" if archive else ".txt"))


def freeze():
    lock = BASE / "lock.json"
    assert not lock.exists()
    paths = [BASE / f for f in ("protocol.md","history.py","bench.py","cases.json","replay.py")]
    for folder in [BASE / k for k in LANGS] + [ROOT / "skills/code-taste", ROOT / "workflows/code-review", ROOT / "src/nomi_engineering_workflows"]:
        paths.extend(p for p in folder.rglob("*") if p.suffix in {".java",".cs",".md",".py",".json",".yaml"})
    records = {"files":{str(p.relative_to(ROOT)):digest(p.read_bytes()) for p in sorted(paths)}, "cases":{}}
    for lang in LANGS:
        masks = set()
        for n in range(3):
            case = lang + str(n)
            packets, context, review = run(case)
            assert all(context in p for p in packets.values())
            masks.add(tuple(p.replace(context,"<context>") for p in packets.values()))
            records["cases"][case] = dict(tree=review["scope"]["tree"], **{k:digest(v.encode()) for k,v in packets.items()})
            for i,pair in enumerate(PAIRS):
                if case in pair:
                    for role,step in [("r","review"),("p","verify")]:
                        location(role,i,pair.index(case)+1).write_text(packets[step])
        assert len(masks) == 1
        assert all(sorted(col)==list("ADU") for col in zip(*(v[0] for v in matrix(case)["variants"])))
    save(lock,records)


if __name__ == "__main__":
    freeze()
