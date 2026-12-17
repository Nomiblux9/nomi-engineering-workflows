"""Replay archived, trusted sources and aggregate blinded judgments. Run here."""
import hashlib
import json
from pathlib import Path

import jsonschema

from verify import review, coding
from blind import save

ROOT = Path('run')
ARMS = ('off', 'on')
PROJECTS = ('feed', 'plan', 'relay')


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def verify_inputs():
    for lock in ('coding.lock', 'review.lock', 'archive.lock'):
        for entry in Path(lock).read_text().splitlines():
            digest, file = entry.split(maxsplit=1)
            if hashlib.sha256(Path(file).read_bytes()).hexdigest() != digest:
                raise ValueError('snapshot mismatch: ' + file)


def aggregate():
    truth = read('hidden/truth.json')
    design = read(ROOT / 'design.json')
    matches = read(ROOT / 'matches.json')
    key = read(ROOT / 'key.json')
    candidates = read(ROOT / 'candidates.json')
    assert set(candidates) == set(matches) == set(key['cr'])
    evidence = read(ROOT / 'behavior.json')
    replay = review()
    prior = read(ROOT / 'reproduction.json')
    # Stack traces may differ between JVMs. The pass/fail matrix must agree.
    for phase, results in replay.items():
        for case, outcome in results.items():
            assert (outcome == 'pass') == (prior[phase][case] == 'pass')
            assert outcome == 'pass' or outcome.startswith('Exception in thread')
    output = {}
    for arm in ARMS:
        checks = coding(ROOT / 'solutions' / arm)
        assert checks == evidence[arm], ('behavior changed', arm, checks)
        projects = {}
        for project in PROJECTS:
            lookup = key[project]
            assert sorted(lookup.values()) == list(ARMS)
            side = next(s for s in 'AB' if lookup[s] == arm)
            rating = design[project][side]
            assert len(rating['points']) == 3 and set(rating['points']) <= {0, 1}
            assert rating['reason'].strip()
            projects[project] = dict(passed=sum(v == 'pass' for v in checks[project].values()),
                                     design=sum(rating['points']), extra=rating['extra'],
                                     unrelated=rating['unrelated'])
        submission = read(ROOT / (arm + '.json'))
        jsonschema.validate(submission, read('review/findings.schema.json'))
        findings = submission['findings']
        found = set()
        clean_hits = set()
        mapped = []
        for n, (group, index) in key['cr'].items():
            if group != arm:
                continue
            item = findings[index]
            assert item['verification']['status'] == 'unverified'
            assert candidates[n] == {k: item[k] for k in
                                     ('file', 'line', 'title', 'evidence', 'suggestion')}
            mapped.append(index)
            file = Path(item['file']).stem
            if file in ('View', 'Labels', 'Filter'):
                clean_hits.add(file)
            match = matches[n]['match']
            assert matches[n]['reason'].strip()
            if match is not None:
                assert match == file and match in truth
                found.add(match)
        assert sorted(mapped) == list(range(len(findings)))
        tp = len(found)
        fp, fn = len(findings) - tp, len(truth) - tp
        cr = dict(tp=tp, fp=fp, fn=fn, clean_files_flagged=sorted(clean_hits),
                  precision=tp/len(findings) if findings else None, recall=tp/len(truth),
                  f1=2*tp/(2*tp+fp+fn), missed=sorted(set(truth)-found),
                  explicit_test_fields=sum(bool(f['verification'].get('test')) for f in findings))
        output[arm] = dict(projects=projects, passed=sum(p['passed'] for p in projects.values()),
                           all_pass=sum(p['passed']==5 for p in projects.values()),
                           design=sum(p['design'] for p in projects.values()), cr=cr)
    return output


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Run without -O')
    verify_inputs()
    summary = aggregate()
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    save(ROOT / 'summary.json', summary)
