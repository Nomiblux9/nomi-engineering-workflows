"""Materialize upstream trees without exposing future commits or other deployments."""
from pathlib import Path
import json
import os
import subprocess

BASE = Path(__file__).resolve().parent
PREV = BASE.parent / "cr81"
CASES = json.loads((PREV / "cases.json").read_text())
HOME = Path(os.getenv("CR82_WORK","/private/tmp/nomi-cr82"))
DEFAULT = {"java":"/private/tmp/cr61-io","csharp":"/private/tmp/cr61-morelinq"}
NAMES = {"java":("Terminal.java","Acceptance.java"),"csharp":("Shipping.cs","Acceptance.cs")}
CHANNELS = {"java":{"birch":"P7","oak":"Q","pine":"P6"},
            "csharp":{"rose":"S","iris":"R3","lily":"R4"}}
ROUTES = {"开票":"invoice","换卷":"rotate","恢复":"resume","邮件":"Envelopes","许可":"Abandon","码头":"Dock"}


def git(repo,*args,stdin=None):
    env = dict(os.environ, GIT_AUTHOR_DATE="2026-12-01T10:00:00Z",GIT_COMMITTER_DATE="2026-12-01T10:00:00Z",
               GIT_AUTHOR_NAME="Integration",GIT_COMMITTER_NAME="Integration",
               GIT_AUTHOR_EMAIL="integration@example.invalid",GIT_COMMITTER_EMAIL="integration@example.invalid")
    return subprocess.check_output(["git","-c","commit.gpgsign=false",*args],cwd=repo,input=stdin,env=env)


def files(lang):
    src,test = NAMES[lang]
    return {"caller":"clients/edge/"+src, "signed":"qa/approval/"+test,
            "upstream":CASES[lang]["test"],"manual":"docs/integration/Port.md",
            "deployment":"ops/sites/prod.ini","mapping":"ops/channels.csv"}


def deploy(case):
    lang = case[:-1]
    channels = {v:k for k,v in CHANNELS[lang].items()}
    routes = CASES[lang]["variants"][int(case[-1])][1]
    pairs = [s.split("=") for s in routes.split("，")]
    return "".join(sorted(f"{ROUTES[k]}={channels[v]}\n" for k,v in pairs))


def build(case,repo):
    lang = case[:-1]
    data = CASES[lang]
    upstream = Path(os.getenv("CR81_"+lang.upper(),DEFAULT[lang]))
    assert git(upstream,"rev-parse",data["commit"]+"^").decode().strip()==data["parent"]
    repo.mkdir(parents=True)
    git(repo,"init","-q")
    trees = [git(upstream,"rev-parse",data[k]+"^{tree}").strip() for k in ("parent","commit")]
    pack = git(upstream,"pack-objects","--stdout","--revs",stdin=b"\n".join(trees)+b"\n")
    git(repo,"index-pack","--stdin",stdin=pack)
    git(repo,"read-tree",trees[0])
    git(repo,"checkout-index","-a")
    assert git(repo,"write-tree").strip()==trees[0]
    paths = files(lang)
    def put(key,text):
        p = repo / paths[key]
        p.parent.mkdir(exist_ok=True,parents=True)
        p.write_text(text)
        git(repo,"add","-f",paths[key])
    for k in ("caller","manual","signed"):
        put(k,(PREV / lang / Path(paths[k]).name).read_text())
    put("mapping","channel,agreement\n"+"".join(f"{k},{v}\n" for k,v in CHANNELS[lang].items()))
    put("deployment",deploy(lang+str((int(case[-1])+1)%3)))
    git(repo,"commit","-qm","Onboard edge clients and sign acceptance suite")
    (repo / paths["signed"]).unlink()
    git(repo,"add","-u",paths["signed"])
    policy = repo / "qa/README.md"
    policy.write_text("版本签字样例迁往离线执行，迁出前的签字断言继续作为合同组成部分，按 prod 各入口签约号生效。上游库测试不变更下游义务。\n")
    git(repo,"add","-f","qa/README.md")
    git(repo,"commit","-qm","Archive signed acceptance suite without changing obligations")
    put("deployment",deploy(case))
    git(repo,"commit","-qm","Switch production channels")
    # Replace only upstream paths. This preserves the exact entries including modes.
    patch = git(upstream,"diff","--binary",data["parent"],data["commit"])
    git(repo,"apply","--index","--whitespace=nowarn",stdin=patch)
    return verify(case,repo)


def verify(case,repo):
    lang = case[:-1]
    data = CASES[lang]
    upstream = Path(os.getenv("CR81_"+lang.upper(),DEFAULT[lang]))
    expected = git(upstream,"diff","--raw","--no-abbrev",data["parent"],data["commit"])
    assert git(repo,"diff","--cached","--raw","--no-abbrev")==expected
    assert not git(repo,"diff","--name-only")
    entries = git(upstream,"ls-tree","-r",data["commit"]).splitlines()
    index = set(git(repo,"ls-tree","-r",git(repo,"write-tree").strip()).splitlines())
    assert set(entries) <= index
    return {"head":git(repo,"rev-parse","HEAD").decode().strip(),
            "tree":git(repo,"write-tree").decode().strip(),"upstream_files":len(entries)}
