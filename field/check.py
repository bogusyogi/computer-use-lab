"""Check the published fixture receipts and distinguish observed effects from task acceptance."""
import json
from pathlib import Path
from collections import Counter
def read(name):
    return list(map(json.loads,Path('field',name+'.jsonl').read_text().splitlines()))
verified=read('verified')
assert len(verified)==len(set(x['case'] for x in verified))==6
for r in verified:
    assert r['matched'] and r['archive']==['r18'] and r['receipt']=='proven'
    assert r['clipboard'] and r['drafts_preserved'] and r['same_window']
    assert all(r['browser_focus']) and r['interruptions']==[]
    assert (r['disk_notes'],r['live_notes'])=={'proven':(1,1),'partial':(1,0),'not done':(0,0)}[r['save']]
assert len(read('map'))==40 and all(r['same_window'] and r['focus_preserved'] and r['actual'] in ([],r['expected']) for r in read('map'))
assert len(read('chart'))==10 and all(x['matched'] for x in read('chart'))
assert len(read('native'))==36 and len(read('consensus'))==12
out={}
for p in sorted(Path('results/final/journey').glob('*.json')):
    counts=out.setdefault(p.stem.rsplit('-',1)[0],Counter())
    for r in json.loads(p.read_text())['rows']:
        if r['arm']!='service':continue
        counts['trials']+=1
        effect=r['archives']=={'r18':1} and r['noted']==1 and r['state']=='done'
        counts['both_effects']+=effect
        counts['matched_with_both_effects']+=effect and r['result']=='as_wanted'
        questions=sum(bool(a.get('ask')) for _,a in r['talk'] or [])
        counts['clarifications']+=questions
        counts['clarifications_on_finished']+=questions if effect else 0
for name,counts in out.items():
    n=counts['both_effects']
    counts['per_finished']=round(counts['clarifications_on_finished']/n,3) if n else None
    counts['per_trial']=round(counts['clarifications']/counts['trials'],3)
print(json.dumps(out,indent=2))
