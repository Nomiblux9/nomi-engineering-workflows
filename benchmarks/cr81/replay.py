"""Prepare independent verification and replay archived answers through the CR workflow."""
from collections import Counter
from random import Random
from bench import (BASE, OUT, PAIRS, ROOT, WORK, digest, location, matrix, read, run, save)
import sys


def response(role, i, j, collect):
    dest = location(role, i, j, True)
    if collect:
        src = location(role, i, j).with_suffix(".json")
        if dest.exists():
            assert read(dest) == read(src)
        else:
            save(dest, read(src))
    return read(dest)


def tasks(indices):
    for i in indices:
        for j,case in enumerate(PAIRS[i],1):
            yield i,j,case


def prepare(indices):
    for i,j,case in tasks(indices):
        data = response("r",i,j,True)
        packets, _, review = run(case,review=data)
        assert digest(packets["review"].encode()) == LOCK["cases"][case]["review"]
        if "verify" in packets:
            location("v",i,j).write_text(packets["verify"])
        print(i,j,case,len(data["findings"]))


def blind(round_id,send):
    rows = []
    for i,j,case in tasks(range(round_id*3,round_id*3+3)):
        for n,f in enumerate(response("r",i,j,False)["findings"]):
            rows.append(((i,j,n), {k:f[k] for k in ("file","line","title","evidence","suggestion")}))
    Random(819+round_id).shuffle(rows)
    prompts = {str(idx):r for idx,(_,r) in enumerate(rows)}
    if send:
        save(WORK / f"grade{round_id}.json",prompts)
        return
    grades = read(OUT / f"grade{round_id}.json")
    assert grades.keys() == prompts.keys()
    assert all(isinstance(g["roots"],list) and set(g["roots"]) <= {0,1,2} and g["why"] for g in grades.values())
    return {key:grades[str(idx)]["roots"] for idx,(key,_) in enumerate(rows)}


LOCK = read(BASE / "lock.json")
for path,expected in LOCK["files"].items():
    assert digest((ROOT / path).read_bytes()) == expected, path


def score_case(i,j,case,grades,collect):
    fixed = matrix(case)
    key = fixed["variants"][int(case[-1])][0]
    rows = [dict(round=i//3+1,case=case,root=f[2],truth=k,open=[],panel=None)
            for f,k in zip(fixed["items"],key)]
    review = response("r",i,j,False)
    extra = []
    checks = []
    for role in ("v","p"):
        args = {"review":review} if role == "v" else {}
        if role == "p" or review["findings"]:
            args["verify"] = response(role,i,j,collect)
        packets,_,result = run(case,**args)
        frozen = LOCK["cases"][case]
        assert result["scope"]["tree"] == frozen["tree"]
        assert digest(packets["review"].encode()) == frozen["review"]
        adv = result["advisory"]
        assert adv["taste"]["mode"] == "auto"
        if "verify" in packets:
            h = digest(packets["verify"].encode())
            if role == "p":
                assert h == frozen["verify"]
            elif collect:
                assert h == digest(location(role,i,j).read_bytes())
            checks.append(dict(packet=f"{role}{i}/{j}",sha256=h,
                               warnings=adv["steps"]["verify_findings"].get("warnings",[])))
        findings = adv["findings"]
        if role == "p":
            assert [f["candidate_indices"] for f in findings] == [[n] for n in range(3)]
            for row,f in zip(rows,findings):
                row["panel"] = f["verification"]["status"]
            continue
        unassigned = dict(enumerate(review["findings"]))
        for f in findings:
            for obs in f["observations"]:
                n = next(n for n,r in unassigned.items() if all(r[k]==obs[k] for k in ("title","evidence")))
                del unassigned[n]
                roots = grades[i,j,n]
                status = f["verification"]["status"]
                if not roots:
                    extra.append([i,j,n,status])
                for root in set(roots):
                    rows[root]["open"].append(status)
        assert not unassigned
    return rows,extra,checks


EXPECTED = {"D":"confirmed","A":"refuted","U":"unverified"}


def summarize(rows):
    counts = {}
    for k in EXPECTED:
        group = [r for r in rows if r["truth"] == k]
        counts[k] = dict(total=len(group), proposed=sum(bool(r["open"]) for r in group),
                         confirmed=sum("confirmed" in r["open"] for r in group),
                         refuted=sum("refuted" in r["open"] for r in group),
                         panel=dict(Counter(r["panel"] for r in group)))
    groups = Counter((r["round"],r["root"]) for r in rows if r["panel"] == EXPECTED[r["truth"]])
    counts["triplets"] = sum(n==3 for n in groups.values())
    counts["duplicates"] = sum(max(0,len(r["open"])-1) for r in rows)
    counts["open_fnr"] = 1 - counts["D"]["confirmed"] / counts["D"]["total"]
    counts["open_fpr"] = counts["A"]["confirmed"] / counts["A"]["total"]
    counts["panel_fnr"] = 1 - counts["D"]["panel"].get("confirmed",0) / counts["D"]["total"]
    counts["panel_fpr"] = counts["A"]["panel"].get("confirmed",0) / counts["A"]["total"]
    return counts


def replay(collect):
    grades = {}
    for n in (0,1):
        if collect:
            name = f"grade{n}.json"
            save(OUT / name, read(WORK / name.replace(".json","-out.json")))
        grades.update(blind(n,False))
    rows,extra,checks = [],[],[]
    for i,j,case in tasks(range(6)):
        cells,others,packets = score_case(i,j,case,grades,collect)
        rows.extend(cells)
        extra.extend(others)
        checks.extend(packets)
    assert len(rows) == 36
    assert Counter((r["round"],r["root"],r["truth"]) for r in rows) == Counter(
        (n,item[2],k) for n in (1,2) for lang in ("java","csharp")
        for item in matrix(lang+"0")["items"] for k in EXPECTED)
    assert len({r["root"] for r in rows}) == 6
    cuts = {"all":rows}
    for n in (1,2):
        for lang in ("java","csharp"):
            cuts[f"{lang}{n}"] = [r for r in rows if r["round"]==n and r["case"].startswith(lang)]
    summary = {k:summarize(v) for k,v in cuts.items()}
    answers = {str(p.relative_to(OUT)):digest(p.read_bytes())
               for p in sorted(OUT.rglob("*.json")) if p.name != "report.json"}
    report = dict(summary=summary,extra=extra,cells=rows,checks=checks,answers=answers)
    print(summary["all"], extra, [c for c in checks if c["warnings"]])
    if collect:
        save(OUT / "report.json", report)
    else:
        assert read(OUT / "report.json") == report


if __name__ == "__main__":
    if sys.argv[1:] == ["prepare"]:
        prepare(range(6))
        for n in (0,1):
            blind(n,True)
    elif sys.argv[1:] in (["collect"],["audit"]):
        replay(sys.argv[1]=="collect")
    else:
        raise SystemExit("Use prepare, collect or audit.")
