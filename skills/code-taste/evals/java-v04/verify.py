"""Replay trusted benchmark Java sources only. Run from this directory."""
import json
import subprocess
import tempfile
from pathlib import Path


def check(sources, test, cases):
    with tempfile.TemporaryDirectory() as out:
        build = subprocess.run(['javac','--release','17','-encoding','UTF-8','-d',out,
                                *sorted(sources.glob('*.java')),f'hidden/{test}.java'],
                               capture_output=True,text=True,timeout=30)
        if build.returncode:
            return {case:'compile: '+build.stderr[:600] for case in cases}
        results = {}
        for case in cases:
            try:
                proc = subprocess.run(['java','-ea','-cp',out,test,case],
                                      capture_output=True,text=True,timeout=6)
                results[case] = 'pass' if proc.returncode==0 else (proc.stderr or 'nonzero exit')[:400]
            except subprocess.TimeoutExpired:
                results[case]='timeout'
        return results


def review():
    truth = json.loads(Path('hidden/truth.json').read_text())
    cases = list(truth)+['View','Labels','Filter']
    runs = {state:check(Path('review')/state,'ReviewCheck',cases) for state in ('before','after')}
    assert all(v=='pass' for v in runs['before'].values()),runs
    assert {k for k,v in runs['after'].items() if v!='pass'}==set(truth),runs
    return runs


def coding(root):
    return {case:check(root/case,case.title()+'Check','12345') for case in ('feed','plan','relay')}


if __name__=='__main__':
    print(json.dumps(review(),indent=2))
