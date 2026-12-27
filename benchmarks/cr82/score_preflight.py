"""Measure preflight retrieval on the frozen cr82 projects without grading agent decisions."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from project import BASE, CASES, build, files


PREFLIGHT = BASE.parents[1] / "skills" / "code-taste" / "scripts" / "preflight.py"
ROLES = {"caller": "caller", "test": "upstream", "signed": "signed", "manual": "manual",
         "deployment": "deployment", "mapping": "mapping"}


def main():
    lock = json.loads((BASE / "lock.json").read_text(encoding="utf-8"))["cases"]
    complete = 0
    hits = 0
    for case, frozen in sorted(lock.items()):
        lang = case[:-1]
        target = CASES[lang]["source"]
        with TemporaryDirectory(prefix="nomi-cr82-") as tmp:
            repo = Path(tmp) / "repo"
            snapshot = build(case, repo)
            if any(snapshot[key] != frozen[key] for key in snapshot):
                raise ValueError(f"cr82 case {case} does not match its frozen snapshot")
            # Batch is both a filename stem and the C# API. DemuxOutputStream is the Java API.
            packet = json.loads(subprocess.check_output(
                [sys.executable, "-I", str(PREFLIGHT), "--repo", str(repo), "collect", target],
            ))
            signed_commit = subprocess.check_output(["git", "rev-parse", "HEAD~2"], cwd=repo, text=True).strip()
            expected = files(lang)
            found = [category for category, role in ROLES.items()
                     if any(ref["path"] == expected[role]
                            and ref["commit"] == (signed_commit if role == "signed" else None)
                            and any(line.strip() for line in ref["text"])
                            for ref in packet["evidence"][category]["candidates"])]
            print(f"{case}: {len(found)}/{len(ROLES)} ({', '.join(found)})", flush=True)
            hits += len(found)
            complete += len(found) == len(ROLES)
    print(f"Source paths and excerpts: {hits}/{len(lock) * len(ROLES)}; complete packets: {complete}/{len(lock)}")
    return int(complete != len(lock))


if __name__ == "__main__":
    sys.exit(main())
