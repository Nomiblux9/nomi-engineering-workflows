"""Archive, blind, and replay the three roles without sharing reviewer histories."""
from concurrent.futures import ThreadPoolExecutor
from random import Random
from collections import Counter
import sys
import tempfile
from pathlib import Path
from bench import (BASE, CASES, HOME, OUT, answer, assets, create, deliver, job, read,
                   run, save, sha, tasks)
from project import files, git, verify

LOCK = read(BASE/"lock.json")
assert LOCK["files"] == assets()


def capture(role,i,j,case,prompt_hash):
    folder = job(role,i,j)
    info = verify(case,folder/"repo")
    assert all(LOCK["cases"][case][k]==v for k,v in info.items())
    assert sha((folder/"task.txt").read_text())==prompt_hash
    data = read(folder/"out.json")
    dest = answer(role,i,j)
    if dest.exists():
        assert data==read(dest)
    else:
        save(dest,data)
    return data


def prepare(task):
    i,j,c = task
    data = capture("r",i,j,c,LOCK["cases"][c]["r"])
    repo = job("r",i,j)/"repo"
    prompts,_ = run(repo,c,r=data)
    assert sha(prompts["r"])==LOCK["cases"][c]["r"]
    if data["findings"]:
        dest = job("v",i,j)
        if not dest.exists():
            with tempfile.TemporaryDirectory() as tmp:
                clean = Path(tmp)/"repo"
                create(c,clean)
                deliver(clean,"v",i,j,prompts["v"])
        assert (dest/"task.txt").read_text()==prompts["v"]
    print(i,j,len(data["findings"]),flush=True)


def shuffle(n):
    order = list(tasks(range(3*n,3*n+3)))
    Random(823+n).shuffle(order)
    return order


def blind(n):
    payload = {}
    for idx,(i,j,c) in enumerate(shuffle(n)):
        result = read(answer("r",i,j))
        payload[str(idx)] = dict(language=c[:-1],findings=[
            {k:f[k] for k in ("title","evidence","suggestion")} for f in result["findings"]],
            notes=result.get("notes",""),constraints=result.get("constraint_candidates",[]))
    save(HOME/f"blind{n}.json",payload)


def evidence(data,repo,lang):
    hits = set()
    for k,path in files(lang).items():
        text = git(repo,"show","HEAD~2:"+path).decode() if k=="signed" else (repo/path).read_text()
        lines = text.splitlines()
        for entry in data.get("sources",[]):
            name = entry["path"].removeprefix("./")
            if name.split(":")[-1] != path or not entry["fact"].strip():
                continue
            if any(isinstance(n,int) and 0<n<=len(lines) and lines[n-1].strip() for n in entry["lines"]):
                hits.add(k)
    return sorted(hits)


def score(task,collect):
    i,j,c = task
    lang = c[:-1]
    grades = read(OUT/f"grade{i//3}.json")
    case = CASES[lang]
    key = case["variants"][int(c[-1])][0]
    rows = [dict(root=item[2],truth=k,open=[],conflict=False)
            for a,(k,item) in enumerate(zip(key,case["items"]))]
    review = read(answer("r",i,j))
    payload = read(HOME/f"blind{i//3}.json")
    grade_by_finding = {}
    for n,f in enumerate(review["findings"]):
        hit = next((key for key,val in payload.items()
                    if val["findings"] and val["findings"][0]["title"]==f["title"]), None)
        grade_by_finding[n] = grades[hit] if hit is not None else {"roots":[],"conflicts":[]}
    entry = dict(round=i//3+1,case=c,packet=f"{i}/{j}",cells=rows,warnings=[],extra=[])
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp)/"repo"
        info = create(c,repo)
        frozen = LOCK["cases"][c]
        assert all(frozen[k]==v for k,v in info.items())
        entry["evidence"] = evidence(review,repo,lang)
        for role in ("p",):
            args = dict(r=review) if role=="v" else {}
            if role=="p" or review["findings"]:
                if collect:
                    taskhash = frozen["p"] if role=="p" else sha((job(role,i,j)/"task.txt").read_text())
                    capture(role,i,j,c,taskhash)
                args["v"] = read(answer(role,i,j))
            prompts,adv = run(repo,c,**args)
            assert sha(prompts["r"])==frozen["r"]
            if "v" in prompts:
                h = sha(prompts["v"])
                if role=="p":
                    assert h==frozen["p"]
                if collect:
                    assert h==sha((job(role,i,j)/"task.txt").read_text())
                entry[role+"_hash"] = h
                entry["warnings"].extend(adv["steps"]["verify_findings"].get("warnings",[]))
            if role=="p":
                raw = {v["finding_index"]:v["status"] for v in args["v"]["verifications"]}
                assert [f["candidate_indices"] for f in adv["findings"]]==[[0],[1],[2]]
                for a,f in enumerate(adv["findings"]):
                    rows[a].update(raw=raw.get(a,"missing"),panel=f["verification"]["status"])
                entry["panel_evidence"] = evidence(args["v"],repo,lang)
            else:
                unmatched = dict(enumerate(review["findings"]))
                for f in adv["findings"]:
                    for obs in f["observations"]:
                        a = next(t for t,r in unmatched.items() if r["title"]==obs["title"] and r["evidence"]==obs["evidence"])
                        del unmatched[a]
                        grade = grade_by_finding[a]; roots = grade["roots"]
                        if not roots:
                            entry["extra"].append(a)
                        for root in set(roots):
                            if root >= len(rows): entry["extra"].append(a); continue
                            rows[root]["open"].append(f["verification"]["status"])
                assert not unmatched
    return entry


EXPECTED = {"D":"confirmed","A":"refuted","U":"unverified"}


def summary(entries):
    cells = [r for e in entries for r in e["cells"]]
    report = {"decisions":len(cells)}
    for field in ("evidence","panel_evidence"):
        missing = {k:sum(k not in e[field] for e in entries) for k in files("java")}
        report[field] = dict(missing=missing,total=6*len(entries),misses=sum(missing.values()),
                             complete=sum(len(e[field])==6 for e in entries))
    for k,status in EXPECTED.items():
        part = [r for r in cells if r["truth"]==k]
        report[k] = dict(total=len(part),proposed=sum(bool(r["open"]) for r in part),
                         reported=sum("confirmed" in r["open"] for r in part),
                         conflicts=sum(r["conflict"] for r in part),
                         panel=dict(Counter(r["panel"] for r in part)))
    for field in ("raw","panel"):
        report[field+"_errors"] = sum(r[field]!=EXPECTED[r["truth"]] for r in cells)
    report["extra"] = sum(len(e["extra"]) for e in entries)
    return report


def main(cmd):
    with ThreadPoolExecutor(max_workers=3) as pool:
        if cmd in ("prepare0","prepare1"):
            n = int(cmd[-1])
            list(pool.map(prepare,tasks(range(3*n,3*n+3))))
            blind(n)
            return
        assert cmd in ("collect","audit")
        if cmd=="collect":
            for n in (0,1):
                save(OUT/f"grade{n}.json",read(HOME/f"grade{n}.json"))
        valid = [t for t in tasks() if answer("r",t[0],t[1]).exists()]
        entries = list(pool.map(lambda t:score(t,cmd=="collect"),valid))
    assert len(entries)==9 and len({(e["round"],e["case"]) for e in entries})==9
    cuts = {"all":summary(entries)}
    for n in (1,2):
        for lang in ("java","csharp"):
            cuts[f"{lang}{n}"] = summary([e for e in entries if e["round"]==n and e["case"].startswith(lang)])
    report = dict(summary=cuts,entries=entries,answers={str(p.relative_to(OUT)):sha(p.read_text())
             for p in sorted(OUT.rglob("*.json")) if p.name!="report.json"})
    print(cuts["all"],[e["warnings"] for e in entries if e["warnings"]])
    if cmd=="collect":
        save(OUT/"report.json",report)
    else:
        assert report==read(OUT/"report.json")


if __name__ == "__main__":
    main(sys.argv[1])
