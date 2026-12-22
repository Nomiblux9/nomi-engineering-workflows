"""Phase 8.2 uses standalone repositories, not preselected snippets."""
import hashlib
import json
import shutil
import sys
import tempfile
from pathlib import Path

import jsonschema
from nomi_engineering_workflows.adapters import AgentResponse
from nomi_engineering_workflows.engine import run_review
from project import BASE, CASES, HOME, PREV, build, verify, git

OUT = BASE / "results"
ROOT = BASE.parents[1]
PAIRS = [("java0","csharp2"), ("java1","csharp1"), ("java2","csharp0"),
         ("csharp1","java0"), ("csharp0","java1"), ("csharp2","java2")]
CONTEXT = "审查这个库升级对当前生产部署中下游业务调用结果的兼容性。范围仅限本项目接入，不审查无关的通用库改进。"
ADDENDUM = "\nUse the repo directory beside this task file as your working directory. Confirm git write-tree matches the input tree before reviewing. Put any review-wide citations in top-level sources. If the tree cannot be found, report the blocker without writing an answer."
def read(p):
    return json.loads(p.read_text())


def save(p,data):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n")


def sha(s):
    return hashlib.sha256(s.encode()).hexdigest()


def tasks(indices=range(6)):
    for i in indices:
        for j,case in enumerate(PAIRS[i],1):
            yield i,j,case


def job(role,i,j):
    return HOME/f"{role}{i}"/str(j)


def answer(role,i,j):
    return OUT/f"{role}{i}"/f"{j}.json"


class Bridge:
    name = "codex"

    def __init__(self,case,responses):
        self.responses = responses
        self.prompts = {}
        data = CASES[case[:-1]]
        self.fixed = {"findings":[dict(file=data["source"],line=n,title=t,evidence=e,suggestion=s,
           severity="medium",category="bug",verification=dict(method="agent-review",status="unverified"))
           for _,n,t,e,s,_ in data["items"]]}

    def invoke(self,req):
        step = "r" if req.step_id=="semantic_review" else "v"
        self.prompts[step] = req.prompt.replace(str(req.run_dir),"<run>")+"\n"+json.dumps(req.schema,ensure_ascii=False)+ADDENDUM
        data = self.responses.get(step,self.fixed if step=="r" else {"verifications":[]})
        jsonschema.validate(data,req.schema)
        return AgentResponse(data,json.dumps(data))


def run(repo,case,**responses):
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        profile = tmp/"profile.json"
        save(profile,dict(name="cr85",context_file="scope.txt",
            gates={"deterministic":{"command":[sys.executable,"-c",
              "import sys,pathlib; assert all(pathlib.Path(p).stat().st_size for p in sys.argv[1:])",
              CASES[case[:-1]]["source"],CASES[case[:-1]]["test"]]}}))
        adapter = Bridge(case,responses)
        review,_,_ = run_review("code-review",repo,profile,tmp/"out",adapter=adapter,mode="staged")
        adv = review["advisory"]
        assert review["verdict"]=="PASS" and adv["taste"]["mode"]=="auto",str(review.get("deterministic"))+str(review.get("blockers"))
        assert all(step["status"]!="ERROR" for step in adv["steps"].values()),adv["steps"]
        assert review["scope"]["tree"] == git(repo,"write-tree").decode().strip()
        return adapter.prompts,adv


def deliver(repo,role,i,j,prompt):
    folder = job(role,i,j)
    shutil.copytree(repo,folder/"repo")
    (folder/"task.txt").write_text(prompt)


def assets():
    paths = [BASE / p for p in ("bench.py","project.py","protocol.md")]
    for folder in [PREV/"java",PREV/"csharp",ROOT/"workflows/code-review",
                   ROOT/"skills/code-taste",ROOT/"src/nomi_engineering_workflows"]:
        paths.extend(p for p in folder.rglob("*") if p.suffix in {".md",".py",".json",".yaml",".cs",".java"})
    paths.append(PREV/"cases.json")
    return {str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(paths)}


def create(case,repo):
    info = build(case,repo)
    (repo/".git/info/exclude").write_text("/scope.txt\n")
    (repo/"scope.txt").write_text(CONTEXT)
    return info


def freeze():
    lock = {"files":assets(),"cases":{}}
    for case in sorted(set(c for _,_,c in tasks())):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)/"repo"
            info = create(case,repo)
            prompts,_ = run(repo,case)
            assert CONTEXT in prompts["r"]
            lock["cases"][case] = dict(info,r=sha(prompts["r"]),p=sha(prompts["v"]))
            for i,j,c in tasks():
                if case==c:
                    deliver(repo,"r",i,j,prompts["r"])
                    deliver(repo,"p",i,j,prompts["v"])
    path = BASE/"lock.json"
    if path.exists():
        assert read(path)==lock
    else:
        save(path,lock)


if __name__ == "__main__":
    freeze()
