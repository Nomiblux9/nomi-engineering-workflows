"""Separate negative controls, added after the primary trial."""
import hashlib
import sys
from pathlib import Path

from bench import ARMS, BASE, LANGS, OUT, lock, read, run, save
from check import probe

controls = BASE / "controls"
frozen = controls / "lock.json"
assert lock() == read(BASE / "lock.json")
hashes = {str(f.relative_to(controls)): hashlib.sha256(f.read_bytes()).hexdigest()
          for f in sorted(controls.rglob("*")) if f.is_file() and f != frozen}
if sys.argv[1] == "check":
    if frozen.exists():
        assert read(frozen) == hashes
    else:
        save(frozen, hashes)
    save(OUT / "control-checks.json", {lang: probe(lang, "control") for lang in LANGS})
else:
    assert hashes == read(frozen)
    phase = sys.argv[1]
    if phase not in {"review", "verify", "replay"}:
        raise SystemExit("Use check, review DIR, verify DIR or replay")
    root = OUT / "controls" if phase == "replay" else Path(sys.argv[2])
    for lang in LANGS:
        trees = set()
        for arm in ARMS:
            folder = root / arm
            folder.mkdir(exist_ok=True, parents=True)
            result = run(folder, arm, lang, phase, control=True)
            if result:
                trees.add(result["tree"])
                assert result["status"] == "COMPLETED"
                save(folder / f"{lang}-final.json", result)
                print(arm, lang, len(result["findings"]))
        assert len(trees) <= 1
