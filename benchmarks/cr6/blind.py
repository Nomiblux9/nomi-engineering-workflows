"""Strip arm metadata before sending candidates to the independent adjudicator."""
import random
from bench import ARMS, LANGS, OUT, read, save


def pool():
    rows = []
    for lang in LANGS:
        for arm in ARMS:
            findings = read(OUT / arm / f"{lang}-review.json")["findings"]
            for index, f in enumerate(findings):
                public = {k: f[k] for k in ("file", "line", "title", "evidence", "suggestion")}
                rows.append(([lang, arm, index], public))
    random.Random(693857).shuffle(rows)
    return ({str(i): f for i, (_, f) in enumerate(rows)},
            {str(i): key for i, (key, _) in enumerate(rows)})


if __name__ == "__main__":
    candidates, key = pool()
    save(OUT / "candidates.json", candidates)
    save(OUT / "key.json", key)
