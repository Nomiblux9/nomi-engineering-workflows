"""Build neutral packets from pinned public Git blobs or local cross-module fixtures."""
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import tiktoken
from nomi_engineering_workflows.engine import _rule_catalog
from nomi_engineering_workflows.taste import load_taste

BASE = Path(__file__).resolve().parent
ROOT = BASE.parents[1]
OUT = BASE / "results"
SKILL = ROOT / "skills/code-taste"
WF = ROOT / "workflows/code-review"
ORDER = ["c2", "j1", "c3", "j2", "c1", "j3"]
ARMS = dict(zip("rstuvw", ("full", "off", "lite", "lite", "full", "off")))
ENC = tiktoken.get_encoding("o200k_base")


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def save(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf8")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def git(repo, *args):
    return subprocess.check_output(["git", "-C", repo, *args])


def material(case, repos):
    root = BASE / case
    if case.endswith("3"):
        def files(rev):
            source = root / rev
            return {p.relative_to(source).as_posix(): p.read_bytes() for p in sorted(source.rglob("*")) if p.is_file()}
        return (root / "CONTRACT.md").read_text(), files("before"), files("after")
    info = read(root / "manifest.json")
    repo = repos[info["repo"]]
    assert git(repo, "rev-parse", info["commit"] + "^").decode().strip() == info["parent"]
    def revision(sha):
        names = set(git(repo, "ls-tree", "-r", "--name-only", sha, "--", *info["paths"]).decode().splitlines())
        return {p: git(repo, "show", sha + ":" + p) for p in info["paths"] if p in names}
    return info["context"], revision(info["parent"]), revision(info["commit"])


def build(case, repos):
    context, old, new = material(case, repos)
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp)
        git(repo, "init", "-q", "--object-format=sha1")
        for files in (old, new):
            for path, data in files.items():
                dest = repo / path
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(data)
            git(repo, "-c", "core.autocrlf=false", "add", "-A")
            if files is old:
                git(repo, "-c", "user.name=Fixture", "-c", "user.email=test@invalid", "commit",
                    "--no-gpg-sign", "--allow-empty", "-qm", "before")
        changed = git(repo, "diff", "--cached", "--name-only").decode().splitlines()
        diff = git(repo, "diff", "--cached", "--no-color", "--no-ext-diff", "--no-textconv").decode()
        taste, full = load_taste(SKILL, repo, changed)
        assert taste["status"] == "LOADED"
    lite = full
    for page in taste["references"]:
        content = (SKILL / "references" / (page + ".md")).read_text()
        lite = lite.replace(content, "\n\n".join(content.split("\n\n")[:2]))
    common = (WF / "steps/03-review.md").read_text() + "\n" + _rule_catalog(WF, changed)
    common += "\n材料已包含完整审查范围，无需 Git。仅报告本次修改引入且能证明的行为回归。\n"
    schema = json.dumps(read(WF / "schemas/findings.schema.json"), ensure_ascii=False)
    task = "\n" + schema + "\n" + context + "\n" + diff
    for name, data in sorted(new.items()):
        task += "\n" + name + "\n" + "\n".join(
            f"{n:3} {line}" for n, line in enumerate(data.decode("utf-8-sig").splitlines(), 1)) + "\n"
    mapping = "\nApplicable IDs by file: " + json.dumps(taste["by_file"], ensure_ascii=False)
    packets = {arm: common + text + task for arm, text in
               (("off", ""), ("full", full + mapping), ("lite", lite + mapping))}
    return packets, taste


def freeze(folder, repos):
    costs = {}
    for case in ORDER:
        packets, taste = build(case, repos)
        costs[case] = {"pages": taste["references"]}
        for arm, text in packets.items():
            data = text.encode()
            costs[case][arm] = dict(sha256=digest(data), bytes=len(data), tokens=len(ENC.encode(text)))
        for alias, arm in ARMS.items():
            order = ORDER if alias in "rst" else ORDER[::-1]
            dest = folder / alias
            dest.mkdir(parents=True, exist_ok=True)
            (dest / f"{order.index(case)+1}.txt").write_bytes(packets[arm].encode())
        dest = folder / "judge" / case
        dest.mkdir(parents=True, exist_ok=True)
        (dest / "input.txt").write_text(packets["off"])
        (dest / "oracle.json").write_bytes((BASE / case / "oracle.json").read_bytes())
    files = [BASE / "protocol.md", BASE / "packets.py"]
    files.extend(p for case in ORDER for p in (BASE / case).rglob("*") if p.is_file() and "__pycache__" not in p.parts)
    manifest = {"cases": costs, "files": {str(p.relative_to(BASE)): digest(p.read_bytes()) for p in sorted(files)}}
    path = BASE / "lock.json"
    if path.exists():
        assert read(path) == manifest
    else:
        save(path, manifest)


if __name__ == "__main__":
    freeze(Path(sys.argv[1]), dict(io=sys.argv[2], morelinq=sys.argv[3]))
