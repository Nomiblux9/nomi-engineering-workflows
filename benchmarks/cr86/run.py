"""Replay the two Phase 8.5 misses and a same-patch deployment control."""
import argparse
import copy
from pathlib import Path
import shutil
import sys

BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE.parent / "cr85"))
from bench import create, read, run, save, sha
from project import git

CASES = ("java0", "csharp1", "csharp2")
OLD = BASE.parent / "cr85"
OUT = BASE / "results"


def check(repo, case):
    frozen = read(OLD / "lock.json")["cases"][case]
    assert git(repo, "write-tree").decode().strip() == frozen["tree"]
    assert git(repo, "rev-parse", "HEAD").decode().strip() == frozen["head"]
    assert not git(repo, "diff", "--name-only")
    assert not git(repo, "ls-files", "--others", "--exclude-standard")


def materialize(root, case, source):
    repo = root / case / "repo"
    if source:
        assert not (source / ".git/objects/info/alternates").exists()
        shutil.copytree(source, repo)
    else:
        create(case, repo)
    check(repo, case)


def prepare(root, case, source):
    materialize(root, case, source)
    folder = root / case
    prompts, _ = run(folder / "repo", case)
    (folder / "review.txt").write_text(prompts["r"])


def verify(root, case):
    folder = root / case
    check(folder / "repo", case)
    prompts, _ = run(folder / "repo", case, r=read(folder / "review.json"))
    assert (folder / "review.txt").read_text() == prompts["r"]
    if "v" in prompts:
        (folder / "verify.txt").write_text(prompts["v"])


def collect(root, case):
    folder = root / case
    check(folder / "repo", case)
    review = read(folder / "review.json")
    responses = {"r": review}
    if (folder / "verify.txt").exists():
        responses["v"] = read(folder / "verify.json")
    prompts, adv = run(folder / "repo", case, **responses)
    assert set(prompts) == set(responses)
    if "v" in responses:
        assert sorted(v["finding_index"] for v in responses["v"]["verifications"]) == sorted(
            i for f in adv["findings"] for i in f["candidate_indices"])
    for role, answer in responses.items():
        name = {"r": "review", "v": "verify"}[role]
        assert (folder / f"{name}.txt").read_text() == prompts[role]
        save(OUT / case / f"{name}.json", answer)
    save(OUT / case / "effective.json", adv)
    save(OUT / case / "inputs.json", {
        "tree": git(folder / "repo", "write-tree").decode().strip(),
        "prompts": {role: sha(prompt) for role, prompt in prompts.items()},
    })


def audit(root, case):
    folder = OUT / case
    repo = root / case / "repo"
    check(repo, case)
    inputs = read(folder / "inputs.json")
    responses = {"r": read(folder / "review.json")}
    if "v" in inputs["prompts"]:
        responses["v"] = read(folder / "verify.json")
    prompts, adv = run(repo, case, **responses)
    assert {role: sha(prompt) for role, prompt in prompts.items()} == inputs["prompts"]
    assert without_timing(adv) == without_timing(read(folder / "effective.json"))
    print(case, "audit passed")


def without_timing(advisory):
    stable = copy.deepcopy(advisory)
    for step in stable["steps"].values():
        step.pop("duration_seconds", None)
    return stable


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=("prepare", "verify", "collect", "audit"))
    parser.add_argument("case", choices=CASES)
    parser.add_argument("root", type=Path)
    parser.add_argument("--snapshot", type=Path)
    args = parser.parse_args()
    if args.step == "prepare":
        prepare(args.root, args.case, args.snapshot)
    else:
        {"verify": verify, "collect": collect, "audit": audit}[args.step](args.root, args.case)
