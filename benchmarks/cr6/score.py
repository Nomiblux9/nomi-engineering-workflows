"""Score the original blind judgments and the confirmed subset separately."""
from collections import Counter

from bench import ARMS, BASE, LANGS, OUT, lock, read, save
from blind import pool


def metrics(labels, gold):
    counts = Counter(labels)
    hits = gold.intersection(counts)
    duplicates = sum(counts[key] - 1 for key in hits)
    n = len(labels)
    fp = counts["FP"]
    assert len(hits) + duplicates + fp == n, "Adjudicate extras before scoring"
    return dict(n=n, tp=len(hits), fn=len(gold - hits), fp=fp, duplicates=duplicates,
                missed=sorted(gold - hits), recall=len(hits) / len(gold),
                precision=len(hits) / n if n else None, false_share=fp / n if n else None,
                duplicate_share=duplicates / n if n else None)


def score():
    assert lock() == read(BASE / "lock.json")
    candidates, key = pool()
    assert candidates == read(OUT / "candidates.json") and key == read(OUT / "key.json")
    judgments = read(OUT / "ratings.json")
    assert judgments.keys() == key.keys()
    assert all(j["reason"].strip() for j in judgments.values())
    mapped = {tuple(coords): judgments[k]["match"] for k, coords in key.items()}
    checks = read(OUT / "checks.json")
    gold = {lang: {row["id"] for row in read(BASE / lang / "hidden/oracle.json")} for lang in LANGS}
    for lang, ids in gold.items():
        assert checks[lang]["before"] == dict.fromkeys(ids, "pass")
        assert set(checks[lang]["after"]) == ids and all("Exception" in s for s in checks[lang]["after"].values())
    trees = {}
    scores = {}
    for arm in ARMS:
        scores[arm] = {}
        raw_all, confirmed_all = [], []
        for lang in LANGS:
            folder = OUT / arm
            raw = read(folder / f"{lang}-review.json")["findings"]
            final = read(folder / f"{lang}-final.json")
            assert final["tree"] == trees.setdefault(lang, final["tree"])
            assert final["taste"]["status"] == ("LOADED" if arm == "on" else "DISABLED")
            assert final["status"] == "COMPLETED" and final["gate"] == "PASS"
            labels = [mapped[lang, arm, i] for i in range(len(raw))]
            confirmed = []
            remaining = set(range(len(raw)))
            for finding in final["findings"]:
                verdicts = set()
                for observation in finding["observations"]:
                    i = next(i for i in sorted(remaining) if all(
                        raw[i][k] == observation[k] for k in ("file", "line", "title", "evidence", "suggestion")))
                    remaining.remove(i)
                    verdicts.add(labels[i])
                assert len(verdicts) == 1, "Mixed roots require manual adjudication"
                if finding["verification"]["status"] == "confirmed":
                    confirmed.append(verdicts.pop())
            assert not remaining
            scores[arm][lang] = dict(raw=metrics(labels, gold[lang]), confirmed=metrics(confirmed, gold[lang]))
            raw_all.extend(labels)
            confirmed_all.extend(confirmed)
        all_ids = set.union(*gold.values())
        scores[arm]["total"] = dict(raw=metrics(raw_all, all_ids), confirmed=metrics(confirmed_all, all_ids))
    return scores


if __name__ == "__main__":
    result = score()
    save(OUT / "scores.json", result)
    for arm in ARMS:
        print(arm, result[arm]["total"])
