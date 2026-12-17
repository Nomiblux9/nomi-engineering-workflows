"""Create a new pair of working directories. Never copy hidden checks."""
import sys
from pathlib import Path

from suite import CASES

ORDER = 'amber river pine fern ash maple fog kite opal lake'.split()


def clarified():
    """Future runs disambiguate the book API. CASES stays the 2026-12-16 pilot."""
    from dataclasses import replace
    tasks = CASES.copy()
    for key in ('pine', 'kite'):
        tasks[key] = replace(tasks[key], brief=tasks[key].brief +
                             "book 是含 'title' 键的字典，标题为字符串，可为空串。")
    return tasks


def prepare(root, cases=CASES):
    order = ORDER if set(cases) == set(CASES) else list(cases)
    assert sorted(order) == sorted(cases)
    for arm in ('off', 'on'):
        folder = root / arm
        folder.mkdir(parents=True)
        for key in order:
            task = cases[key]
            (folder / (key + '.py')).write_text(task.starter, encoding='utf8')
        (folder / 'tasks.txt').write_text(
            '\n'.join(f'{k}.py  {cases[k].brief}' for k in order), encoding='utf8')


if __name__ == '__main__':
    from extension import EXTRA
    prepare(Path(sys.argv[1]), EXTRA if '--extra' in sys.argv else clarified())
