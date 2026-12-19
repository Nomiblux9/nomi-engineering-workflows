"""Reproduce both blind scores and the stricter cross-review sensitivity analysis."""
import random
import sys
from blind import pool
from packets import ARMS, BASE, ENC, ORDER, OUT, digest, read, save

# Normalize names supplied independently by each blind reviewer.
EXTRAS = {
    "idle-slot": ["batch-drain-blocks-refill", "merge-slot-starvation"],
    "nonpositive": ["nonpositive-concurrency-rejected", "nonpositive-concurrency"],
    "overlap-disposal": ["disposal-outside-concurrency-limit", "disposal-concurrency",
                         "disposal-exceeds-concurrency-limit"],
    "disposal-abort": ["dispose-failure-skips-cleanup", "cleanup-short-circuit"],
    "eager-outer": ["eager-source-enumeration"],
    "synchronous-starvation": ["synchronous-stream-starvation"],
    "encoder-fallback": ["encoder-fallback", "encoder-overwrites-fallback-charset"],
}
NORMAL = {slug: key for key, names in EXTRAS.items() for slug in names}
GOLD = {case: {row["id"] for row in read(BASE / case / "oracle.json")} for case in ORDER}


def label(rating, case):
    value = rating["match"]
    assert rating["reason"].strip()
    if value == "EXTRA":
        name = NORMAL[rating["slug"]]
        assert case == ("j1" if name == "encoder-fallback" else "c1")
        return name
    assert value in GOLD[case] or value == "FP"
    return value


def judgments():
    rows, refs = {}, []
    for r in (1, 2):
        candidates, key = pool(r)
        assert read(OUT / f"pool{r}.json") == candidates and read(OUT / f"key{r}.json") == key
        ratings = read(OUT / f"ratings{r}.json")
        assert ratings.keys() == key.keys()
        for idx, (alias, case, pos) in key.items():
            ref = f"{r}-{idx}"
            rows[ref] = [alias, case, pos, label(ratings[idx], case)]
            if case in ("j1", "c1"):
                refs.append(ref)
    random.Random(52824).shuffle(refs)
    assert read(OUT / "cross-key.json") == {str(i): ref for i, ref in enumerate(refs)}
    cross = read(OUT / "cross-ratings.json")
    assert cross.keys() == {str(i) for i in range(len(refs))}
    for i, ref in enumerate(refs):
        rows[ref].append(label(cross[str(i)], rows[ref][1]))
    return rows


def metrics(rows, aliases, cases, strict):
    gold = set.union(*(GOLD[case] for case in cases))
    hits = {alias: set() for alias in aliases}
    extras = {alias: set() for alias in aliases}
    n = fp = duplicates = 0
    for alias, case, _, raw, *other in rows.values():
        if alias not in aliases or case not in cases:
            continue
        n += 1
        value = other[0] if strict and other else raw
        if value == "FP":
            fp += 1
            continue
        found = hits[alias] if value in gold else extras[alias]
        duplicates += int(value in found)
        found.add(value)
    tp = sum(map(len, hits.values()))
    extra = sum(map(len, extras.values()))
    assert tp + extra + duplicates + fp == n
    possible = len(aliases) * len(gold)
    return dict(n=n, tp=tp, fn=possible-tp, fp=fp, duplicates=duplicates,
                recall=tp / possible if possible else None,
                false_share=fp / n if n else None, duplicate_share=duplicates / n if n else None,
                extra=extra, extra_ids=sorted(set.union(*extras.values())),
                common_hits=sorted(set.intersection(*hits.values())),
                common_extras=sorted(set.intersection(*extras.values())))


def score():
    frozen = read(BASE / "lock.json")
    for path, expected in frozen["files"].items():
        assert digest((BASE / path).read_bytes()) == expected, path
    reproduced = (OUT / "extras.txt").read_text().splitlines()
    assert set(reproduced) == {k + " reproduced" for k in EXTRAS if k != "encoder-fallback"}
    assert (OUT / "reset.txt").read_text().splitlines() == ["parent 41", "commit 4100", "fix 4100"]
    rows = judgments()
    summary = {"disagreements": [ref for ref, row in rows.items() if row[3] != row[-1]]}
    for arm in ("off", "full", "lite"):
        aliases = [key for key, value in ARMS.items() if value == arm]
        costs = {field: sum(item[arm][field] for item in frozen["cases"].values()) for field in ("tokens", "bytes")}
        outputs = [
            sum(len(ENC.encode((OUT / a / f"{c}.json").read_text())) for c in ORDER) for a in aliases]
        result = summary[arm] = dict(input_per_round=costs, output_tokens_by_round=outputs)
        for mode in ("blind", "strict"):
            strict = mode == "strict"
            groups = {"all": ORDER, "history": ["j1", "j2", "c1", "c2"], "chain": ["j3", "c3"],
                      "clean": ["j2"]}
            scores = result[mode] = {k: metrics(rows, aliases, cases, strict) for k, cases in groups.items()}
            scores["by_round"] = [metrics(rows, [alias], ORDER, strict) for alias in aliases]
    return summary


if __name__ == "__main__":
    result = score()
    if sys.argv[1:] == ["--write"]:
        save(OUT / "scores.json", result)
    else:
        assert result == read(OUT / "scores.json")
    for arm in ("off", "full", "lite"):
        print(arm, result[arm]["input_per_round"])
        for mode in ("blind", "strict"):
            print(mode, {k: result[arm][mode]["all"][k] for k in ("n", "tp", "fp", "duplicates", "extra")})
