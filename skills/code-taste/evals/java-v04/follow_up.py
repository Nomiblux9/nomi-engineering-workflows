"""Post-hoc check of proposed regression scenarios, independent of score.py."""
from verify import check, Path, json
from blind import save
import shutil
import tempfile


def main():
    cases = list(json.loads(Path('hidden/truth.json').read_text()))
    reports = {}
    for version in ('before', 'after'):
        reports[version] = check(Path('review') / version, 'FollowUp', cases)
    if not all(v == 'pass' for v in reports['before'].values()):
        raise ValueError(reports['before'])
    if not all(v.startswith('Exception in thread') for v in reports['after'].values()):
        raise ValueError(reports['after'])
    with tempfile.TemporaryDirectory() as folder:
        fixed = Path(folder)
        for case in cases:
            shutil.copytree('review/after', fixed, dirs_exist_ok=True)
            shutil.copy(Path('review/before') / (case+'.java'), fixed)
            outcome = check(fixed, 'FollowUp', [case])
            if outcome[case] != 'pass':
                raise ValueError(outcome)
            reports.setdefault('only_target_reverted_in_tmp', {}).update(outcome)
    save(Path('run/follow-up.json'), reports)
    print('Follow-up: all six pass before, fail after, pass with individual change reverted')


if __name__ == '__main__':
    main()
