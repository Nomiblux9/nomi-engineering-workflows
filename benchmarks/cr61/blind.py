"""Validate raw returns, strip metadata, and randomize each round independently."""
import random
import shutil
import sys
from pathlib import Path
import jsonschema
from packets import ARMS, BASE, ORDER, OUT, WF, digest, read, save


def pool(round_id):
    rows = []
    schema = read(WF / "schemas/findings.schema.json")
    for alias in ("rst" if round_id == 1 else "uvw"):
        for case in ORDER:
            response = read(OUT / alias / (case + ".json"))
            jsonschema.validate(response, schema)
            for i, finding in enumerate(response["findings"]):
                assert finding["verification"]["status"] == "unverified"
                row = {k: finding[k] for k in ("file", "line", "title", "evidence", "suggestion")}
                rows.append(([alias, case, i], dict(case=case, **row)))
    random.Random(61002 + round_id).shuffle(rows)
    return ({str(i): row for i, (_, row) in enumerate(rows)}, {str(i): key for i, (key, _) in enumerate(rows)})


def collect(root, round_id):
    locked = read(BASE / "lock.json")["cases"]
    for alias in ("rst" if round_id == 1 else "uvw"):
        (OUT / alias).mkdir(exist_ok=True)
        for i, case in enumerate(ORDER if round_id == 1 else ORDER[::-1], 1):
            packet = root / alias / f"{i}.txt"
            assert digest(packet.read_bytes()) == locked[case][ARMS[alias]]["sha256"]
            shutil.copy(packet.with_suffix(".json"), OUT / alias / (case + ".json"))
    candidates, key = pool(round_id)
    save(OUT / f"key{round_id}.json", key)
    save(OUT / f"pool{round_id}.json", candidates)
    save(root / "judge" / f"pool{round_id}.json", candidates)
    print(len(key), "candidates")


if __name__ == "__main__":
    collect(Path(sys.argv[1]), int(sys.argv[2]))
