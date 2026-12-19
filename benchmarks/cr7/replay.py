"""Measure just the Taste context for archived Phase 6.1 lite observations."""
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from nomi_engineering_workflows.findings import group_candidates, prepare
from nomi_engineering_workflows.taste import select_taste

BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE.parent / "cr61"))
from packets import ENC, ORDER, OUT, SKILL, git, material, read, save


def measure(case, repos):
    _, before, after = material(case, repos)
    result = []
    with TemporaryDirectory() as tmp:
        repo = Path(tmp)
        git(repo, "init", "-q")
        for tree in (before, after):
            for file, content in tree.items():
                target = repo / file
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(content)
            git(repo, "-c", "core.autocrlf=false", "add", "-A")
            if tree is before:
                git(repo, "-c", "user.name=Fixture", "-c", "user.email=test@invalid",
                    "commit", "--no-gpg-sign", "--allow-empty", "-qm", "base")
        names = git(repo, "diff", "--cached", "--name-only").decode().splitlines()
        for arm in ("t", "u"):
            raw = read(OUT / arm / f"{case}.json")["findings"]
            for mode in ("auto", "lite", "full"):
                selection = select_taste(SKILL, repo, names)
                assert selection.record["status"] == "LOADED"
                first = selection.prompt("semantic_review", mode, [])
                items = group_candidates([prepare(f, "replay", selection.record, repo) for f in raw])
                second = selection.prompt("verify_findings", mode, items) if items else ""
                steps = selection.record["steps"]
                if mode == "auto":
                    assert not steps["semantic_review"]["full_references"]
                result.append(dict(case=case, arm=arm, mode=mode,
                                   semantic_tokens=len(ENC.encode(first)), verification_tokens=len(ENC.encode(second)),
                                   expanded=steps.get("verify_findings", {}).get("full_references", [])))
    return result


if __name__ == "__main__":
    repos = dict(io=sys.argv[1], morelinq=sys.argv[2])
    data = [row for case in ORDER for row in measure(case, repos)]
    for mode in ("auto", "lite", "full"):
        rows = [r for r in data if r["mode"] == mode]
        print(mode, sum(r["semantic_tokens"] for r in rows), sum(r["verification_tokens"] for r in rows))
    if "--write" in sys.argv:
        save(BASE / "costs.json", data)
    else:
        assert data == read(BASE / "costs.json")
