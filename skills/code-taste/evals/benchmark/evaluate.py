"""Run trusted local submissions, blind patches, then combine independent ratings."""
import argparse
import difflib
import hashlib
import json
import random
import subprocess
import sys
import tempfile
from pathlib import Path

from prepare import ORDER, clarified
from suite import CASES

ARMS = ('off', 'on')


def write_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf8')


def run(code, checks):
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / 'task.py'
        p.write_text(code + '\n' + checks, encoding='utf8')
        try:
            result = subprocess.run([sys.executable, '-I', str(p)], cwd=tmp,
                                    capture_output=True, timeout=5, text=True)
        except subprocess.TimeoutExpired:
            return 'timeout'
        if result.returncode:
            return (result.stderr.strip().splitlines() or ['nonzero exit'])[-1]
        if not result.stdout.endswith('CHECKS_FINISHED\n'):
            return 'checks not completed'
        return 'pass'


def check(code, case):
    return run(code, case.checks + "\nprint('CHECKS_FINISHED')")


def collect(root, out, seed, cases=CASES):
    out.mkdir(parents=True, exist_ok=False)
    blind = out / 'blind'
    blind.mkdir()
    rng = random.Random(seed)
    mapping = {}
    for key in (ORDER if set(cases) == set(CASES) else cases):
        case = cases[key]
        record = dict(task=case.brief, criterion=case.criterion, starter=case.starter)
        mapping[key] = dict(zip('AB', rng.sample(ARMS, 2)))
        for side, arm in mapping[key].items():
            code = (root / arm / (key + '.py')).read_text(encoding='utf8')
            patch = ''.join(difflib.unified_diff(case.starter.splitlines(True),
                            code.splitlines(True), 'a/' + key + '.py', 'b/' + key + '.py'))
            record[side] = dict(patch=patch, behavior=check(code, case), code=code)
        write_json(blind / (key + '.json'), record)
    write_json(out / 'key.json', mapping)
    base = Path(__file__).resolve().parent
    files = [base / x for x in ('suite.py','protocol.md','prepare.py','evaluate.py', 'extension.py')]
    skill = base.parents[1]
    files += [skill / 'SKILL.md', *sorted((skill / 'references/principles').glob('*.md'))]
    write_json(out / 'inputs.json', dict(version='clarified' if 'kite' in cases else 'extra', seed=seed, python=sys.version.split()[0],
               sha256={str(f.relative_to(skill)):hashlib.sha256(f.read_bytes()).hexdigest()
                       for f in files}))


def score(out, cases=CASES):
    mapping = json.loads((out / 'key.json').read_text())
    ratings = json.loads((out / 'ratings.json').read_text())
    if set(ratings) != set(cases):
        raise ValueError('missing/extra ratings')
    rows = {}
    for key in (ORDER if set(cases) == set(CASES) else cases):
        case = cases[key]
        record = json.loads((out / 'blind' / (key + '.json')).read_text())
        if (record['starter'], record['task'], record['criterion']) != (case.starter, case.brief, case.criterion):
            raise ValueError('task changed: ' + key)
        rows[key] = {}
        if set(mapping[key].values()) != set(ARMS):
            raise ValueError('bad key')
        for side in 'AB':
            r = ratings[key][side]
            data = record[side]
            if check(data['code'], case) != data['behavior']:
                raise ValueError('cannot replay ' + key)
            if not r['reason'].strip() or any(type(r[k]) is not bool for k in ('design','extra','unrelated')):
                raise ValueError('invalid rating')
            delivered = bool(data['patch'].strip())
            rows[key][mapping[key][side]] = dict(
                behavior=data['behavior']=='pass', design=r['design'] and delivered,
                extra=r['extra'], unrelated=r['unrelated'],
                restraint=case.keep and delivered and r['design'] and not r['extra'] and not r['unrelated'])
    totals = {arm:{k:sum(row[arm][k] for row in rows.values()) for k in next(iter(rows.values()))[arm]}
              for arm in ARMS}
    write_json(out / 'summary.json', dict(totals=totals, cases=rows))
    print(totals)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('out', type=Path)
    parser.add_argument('--collect', type=Path)
    parser.add_argument('--seed', type=int)
    parser.add_argument('--extra', action='store_true')
    args = parser.parse_args()
    from extension import EXTRA
    selected = EXTRA if args.extra else clarified()
    if not args.collect and not args.extra:
        meta = json.loads((args.out / 'inputs.json').read_text())
        if meta.get('version', 'pilot') == 'pilot':
            selected = CASES
    if args.collect:
        collect(args.collect, args.out, args.seed if args.seed is not None else random.getrandbits(64), selected)
    else:
        score(args.out, selected)
