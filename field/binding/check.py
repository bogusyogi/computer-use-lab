"""Independent receipt recount and paired coverage checks. No caller is invoked."""
import json
from collections import Counter,defaultdict
from pathlib import Path

root=Path(__file__).parent
r=json.loads((root/'results.json').read_text())
tallies=defaultdict(Counter)
paired=defaultdict(Counter)
pairs=[('conditional_linked','conditional_one_hint'),('conditional_one_hint','declared'),
       ('linked','conditional_linked'),('near','conditional_near')]
assert len(r['trials_detail'])==r['n']==840
for receipt in r['trials_detail']:
    values={}
    tag=None
    for ch in receipt:
        if ch=='!':
            assert tag and values[tag] in ('L','H')
            tallies[tag]['refused_attempt']+=1
            tag=None
            continue
        tag=r['policies'][len(values)]
        values[tag]=ch
        tallies[tag][dict(R='right',I='invalid',L='lost',W='wrong_object',H='held')[ch]]+=1
    assert list(values)==r['policies']
    is_valid=values['declared'] in ('R','L')
    assert all((v in ('R','L','W'))==is_valid for v in values.values())
    for a,b in pairs:
        paired[a+' vs '+b][values[a]+values[b]]+=1
assert tallies==r['totals'] and all(r['criteria'].values())
for name,rows in r['by_case'].items():
    assert len(rows)==21
    assert all(sum(n for k,n in c.items() if k!='refused_attempt')==40 for c in rows.values())
    assert all(sum(c.get(k,0) for c in rows.values())==v for k,v in r['totals'][name].items())
print(json.dumps(dict(n=r['n'],paired=paired),indent=2))
