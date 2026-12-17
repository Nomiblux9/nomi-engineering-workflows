"""Post-hoc diagnostics on the original pilot, never overwrite frozen scores."""
import ast
import json
from dataclasses import replace
from pathlib import Path

from evaluate import check, write_json
from suite import CASES

root = Path(__file__).resolve().parent / 'pilot'
identical, syntax, replay = [], [], {}
for key, case in CASES.items():
    row = json.loads((root / 'blind' / (key + '.json')).read_text())
    left, right = row['A']['code'], row['B']['code']
    if left == right:
        identical.append(key)
    if ast.dump(ast.parse(left)) == ast.dump(ast.parse(right)):
        syntax.append(key)
    if key in ('kite', 'pine'):
        # Same transitions, books expressed through attributes.
        checks = ('from types import SimpleNamespace as Book\n' +
                  case.checks.replace("{'title': ''}", "Book(title='')")
                  .replace("{'title':'other'}", "Book(title='other')")
                  .replace("{'title':'again'}", "Book(title='again')")
                  .replace("b['title']", "b.title"))
        replay[key] = {side: check(row[side]['code'], replace(case, checks=checks))
                       for side in 'AB'}
diagnostics = dict(identical=identical, same_ast=syntax, attribute_replay=replay)
write_json(root / 'audit.json', diagnostics)
print(diagnostics)
