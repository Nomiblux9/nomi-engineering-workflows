"""Prepare a new anonymized judging packet. Never share the key with a judge."""
import json
import random
import shutil
import sys
from pathlib import Path

def save(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2)+'\n')

def build(out, evidence):
    out.mkdir(parents=True, exist_ok=True)
    key = {}
    for project in ('feed','plan','relay'):
        key[project] = dict(zip('AB', random.SystemRandom().sample(['off','on'],2)))
        for side, arm in key[project].items():
            shutil.copytree(evidence/'solutions'/arm/project, out/project/side)
    shutil.copytree('base',out/'base',dirs_exist_ok=True)
    for f in ['protocol.md','clarification.txt']:
        shutil.copy(f,out/f)
    save(evidence/'key.json',key)

def anonymize(out,evidence):
    key = json.loads((evidence/'key.json').read_text())
    shutil.copytree('review',out/'review')
    shutil.copy('hidden/truth.json',out)
    entries=[]
    for arm in ('off','on'):
        data=json.loads((evidence/(arm+'.json')).read_text())
        for i,item in enumerate(data['findings']):
            entries.append((arm,i,{k:item[k] for k in ('file','line','title','evidence','suggestion')}))
    random.SystemRandom().shuffle(entries)
    key['cr']={str(n):[arm,i] for n,(arm,i,item) in enumerate(entries)}
    save(out/'candidates.json',{str(n):item for n,(_,_,item) in enumerate(entries)})
    save(evidence/'key.json',key)

if __name__=='__main__':
    (anonymize if '--cr' in sys.argv else build)(Path(sys.argv[1]),Path(sys.argv[2]))
