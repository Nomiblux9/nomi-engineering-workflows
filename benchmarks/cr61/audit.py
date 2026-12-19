"""Regenerate the prompt packets and rerun behavior checks in disposable directories."""
import subprocess as sp
import sys
import tempfile
from pathlib import Path

from packets import BASE, OUT, freeze, read
from score import score


def check(script, *args):
    return sp.check_output([sys.executable, BASE / script, *args], text=True, timeout=300)


def audit(io, morelinq):
    if not (BASE / "lock.json").is_file():
        raise FileNotFoundError("Frozen experiment required")
    with tempfile.TemporaryDirectory() as tmp:
        freeze(Path(tmp), {"io": io, "morelinq": morelinq})
    results = (check("java_history.py", io) + check("c1/check.py", morelinq) +
               check("c2/check.py", morelinq) + check("chain.py"))
    lines = [line for line in results.splitlines() if line.startswith(
        ("j1 ", "j2 ", "parent ", "commit ", "fix ", "J3a ", "J3b ", "C3a ", "C3b "))]
    assert lines == (OUT / "behavior.txt").read_text().splitlines()
    assert check("extras/check.py", morelinq) == (OUT / "extras.txt").read_text()
    assert check("extras/reset.py", io) == (OUT / "reset.txt").read_text()
    assert score() == read(OUT / "scores.json")
    print("Verified packet digests, primary and follow-up probes, blind pools and scores.")


if __name__ == "__main__":
    audit(*sys.argv[1:])
