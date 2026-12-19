"""Rebuild review packets and compare them with the bytes delivered to reviewers."""
import hashlib
import shutil
import tempfile
from pathlib import Path

from bench import ARMS, BASE, LANGS, OUT, read, run
from score import score


def audit():
    assert score() == read(OUT / "scores.json")
    controls = BASE / "controls"
    hashes = read(controls / "lock.json")
    assert hashes == {str(f.relative_to(controls)): hashlib.sha256(f.read_bytes()).hexdigest()
                      for f in controls.rglob("*") if f.is_file() and f.name != "lock.json"}
    assert read(OUT / "control-checks.json") == {
        lang: revs["before"] for lang, revs in read(OUT / "checks.json").items()
    }
    inputs = read(OUT / "packets.json")
    trees = {}
    with tempfile.TemporaryDirectory() as tmp:
        for arm in ARMS:
            folder = Path(tmp) / arm
            folder.mkdir()
            for lang in LANGS:
                for phase in ("review", "verify"):
                    name = f"{lang}-{phase}"
                    run(folder, arm, lang, phase)
                    data = (folder / f"{name}.txt").read_bytes()
                    assert inputs[f"{arm}/{name}.txt"] == dict(bytes=len(data), sha256=hashlib.sha256(data).hexdigest())
                    shutil.copy(OUT / arm / f"{name}.json", folder)
                assert run(folder, arm, lang, "replay") == read(OUT / arm / f"{lang}-final.json")
                control = OUT / "controls" / arm
                result = run(control, arm, lang, "replay", control=True)
                assert result == read(control / f"{lang}-final.json")
                assert result["tree"] == trees.setdefault(lang, result["tree"])
                assert result["taste"]["status"] == ("LOADED" if arm == "on" else "DISABLED")
                assert not result["findings"] and result["status"] == "COMPLETED"
    print("Matched all eight primary packets, review outputs, controls and scores.")


if __name__ == "__main__":
    audit()
