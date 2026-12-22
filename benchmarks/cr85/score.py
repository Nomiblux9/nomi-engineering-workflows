"""Collect authentic answers, prepare blind packets, and replay the frozen runner."""
from concurrent.futures import ThreadPoolExecutor
from collections import Counter
from pathlib import Path
from random import Random
import argparse
import tempfile

from bench import BASE, HOME, OUT, answer, assets, create, deliver, job, read, run, save, sha, tasks
from project import CASES, files, verify

EXPECTED = {"D": "confirmed", "A": "refuted", "U": "unverified"}
LOCK = BASE / "lock.json"


def collect(role, task, prompt_hash):
    i, j, case = task
    folder = job(role, i, j)
    assert sha((folder / "task.txt").read_text()) == prompt_hash
    info = verify(case, folder / "repo")
    assert all(read(LOCK)["cases"][case][key] == value for key, value in info.items())
    src = folder / "out.json"
    dest = answer(role, i, j)
    if dest.exists():
        assert dest.read_bytes() == src.read_bytes()
    else:
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(src.read_bytes())
    return read(dest)


def prepare(task):
    i, j, case = task
    frozen = read(LOCK)["cases"][case]
    review = collect("r", task, frozen["r"])
    prompts, _ = run(job("r", i, j) / "repo", case, r=review)
    assert sha(prompts["r"]) == frozen["r"]
    if review["findings"] and not job("v", i, j).exists():
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "repo"
            create(case, repo)
            deliver(repo, "v", i, j, prompts["v"])


def blind_inputs(round_index):
    ordered = list(tasks(range(3 * round_index, 3 * round_index + 3)))
    Random(850 + round_index).shuffle(ordered)
    return {f"packet-{number}": (task, {
        "language": task[2][:-1],
        "findings": {str(n): {k: f[k] for k in ("title", "evidence", "suggestion", "conflict") if k in f}
                     for n, f in enumerate(review["findings"])},
        "notes": review.get("notes", ""),
    }) for number, task in enumerate(ordered)
        for review in [read(answer("r", task[0], task[1]))]}


def grade_answers(round_index, capture):
    packets = blind_inputs(round_index)
    dest = OUT / f"grade{round_index}.json"
    if capture:
        src = HOME / dest.name
        if dest.exists():
            assert dest.read_bytes() == src.read_bytes()
        else:
            dest.write_bytes(src.read_bytes())
    grades = read(dest)
    assert set(grades) == set(packets), "Grades must include exactly the blinded packet IDs"
    result = {}
    for key, (task, packet) in packets.items():
        grade = grades[key]
        assert set(grade) == {"roots", "conflicts", "why"}
        assert set(grade["roots"]) == set(packet["findings"]), ("finding indices", key)
        for roots in [*grade["roots"].values(), grade["conflicts"]]:
            assert isinstance(roots, list) and all(type(n) is int and 0 <= n < 3 for n in roots)
            assert len(roots) == len(set(roots))
        assert isinstance(grade["why"], str) and grade["why"].strip()
        result[task] = grade
    return result


def score(task, grade, capture):
    i, j, case = task
    lang = case[:-1]
    frozen = read(LOCK)["cases"][case]
    data = CASES[lang]
    labels = data["variants"][int(case[-1])][0]
    rows = [dict(truth=label, root=item[2], proposed=False, confirmed=False,
                 conflict=n in grade["conflicts"]) for n, (label, item) in enumerate(zip(labels, data["items"]))]
    review = read(answer("r", i, j))
    hashes, warnings = {}, {}
    extras = []
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp) / "repo"
        assert all(frozen[key] == value for key, value in create(case, repo).items())
        for role in ("v", "p"):
            responses = {"r": review} if role == "v" else {}
            if role == "p" or review["findings"]:
                if capture:
                    prompt_hash = frozen["p"] if role == "p" else sha((job(role, i, j) / "task.txt").read_text())
                    collect(role, task, prompt_hash)
                responses["v"] = read(answer(role, i, j))
                hashes[role] = sha(answer(role, i, j).read_text())
            prompts, adv = run(repo, case, **responses)
            assert sha(prompts["r"]) == frozen["r"]
            if role == "p" or review["findings"]:
                if role == "p":
                    assert sha(prompts["v"]) == frozen["p"]
                if capture:
                    assert sha(prompts["v"]) == sha((job(role, i, j) / "task.txt").read_text())
                hashes[role + "_prompt"] = sha(prompts["v"])
            warnings[role] = {step: r["warnings"] for step, r in adv["steps"].items() if r.get("warnings")}
            if role == "p":
                assert [f["candidate_indices"] for f in adv["findings"]] == [[0], [1], [2]]
                raw = {v["finding_index"]: v["status"] for v in responses["v"]["verifications"]}
                assert set(raw) == {0, 1, 2} and len(responses["v"]["verifications"]) == 3
                for n, f in enumerate(adv["findings"]):
                    decision = f["verification"]
                    rows[n].update(raw=raw[n], effective=decision["status"], structured="conflict" in decision)
                continue
            for n, f in enumerate(review["findings"]):
                roots = grade["roots"][str(n)]
                if not roots:
                    extras.append(n)
                for root in roots:
                    rows[root]["proposed"] = True
            remaining = dict(enumerate(review["findings"]))
            for f in adv["findings"]:
                for obs in f["observations"]:
                    n = next(n for n, raw in remaining.items() if
                             (raw["title"], raw["evidence"]) == (obs["title"], obs["evidence"]))
                    remaining.pop(n)
                    for root in grade["roots"][str(n)]:
                        rows[root]["confirmed"] |= f["verification"]["status"] == "confirmed"
            assert not remaining
            sources = adv["evidence_sources"] + [c for f in adv["findings"] for obs in f["observations"]
                                                for c in obs.get("evidence_sources", [])]
            for f in adv["findings"]:
                for obs in f["observations"]:
                    sources.extend(obs.get("conflict", {}).get("sources", []))
            evidence = {key: any(c["source"].split(":", 1)[-1] == path
                                and (key != "signed" or c["source"].startswith("history@"))
                                for c in sources)
                        for key, path in files(lang).items()}
    return dict(case=case, round=i // 3 + 1, packet=f"{i}/{j}", rows=rows, evidence=evidence,
                warnings=warnings, extras=extras, hashes=hashes)


def summarize(entries):
    rows = [row for entry in entries for row in entry["rows"]]
    result = {}
    for label in EXPECTED:
        subset = [row for row in rows if row["truth"] == label]
        result[label] = dict(total=len(subset), proposed=sum(row["proposed"] for row in subset),
                             confirmed=sum(row["confirmed"] for row in subset),
                             conflicts=sum(row["conflict"] for row in subset),
                             structured=sum(row["structured"] for row in subset),
                             raw=dict(Counter(row["raw"] for row in subset)),
                             effective=dict(Counter(row["effective"] for row in subset)))
    result["sources"] = {key: sum(entry["evidence"][key] for entry in entries) for key in files("java")}
    result["extras"] = sum(len(entry["extras"]) for entry in entries)
    return result


def main(command):
    assert read(LOCK)["files"] == assets()
    with ThreadPoolExecutor(max_workers=3) as pool:
        if command.startswith("prepare"):
            n = int(command[-1])
            list(pool.map(prepare, tasks(range(3*n, 3*n + 3))))
            save(HOME / f"blind{n}.json", {key: packet for key, (_, packet) in blind_inputs(n).items()})
            return
        capture = command == "collect"
        grades = grade_answers(0, capture) | grade_answers(1, capture)
        entries = list(pool.map(lambda t: score(t, grades[t], capture), tasks()))
    report = dict(summary=summarize(entries), by_round={str(n): summarize([e for e in entries if e["round"] == n])
                  for n in (1, 2)}, entries=entries,
                  answers={str(p.relative_to(OUT)): sha(p.read_text()) for p in sorted(OUT.rglob("*.json"))
                           if p.name != "report.json"})
    print(report["summary"])
    if capture:
        save(OUT / "report.json", report)
    else:
        assert read(OUT / "report.json") == report


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=("prepare0", "prepare1", "collect", "audit"))
    main(parser.parse_args().command)
