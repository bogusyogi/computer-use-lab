"""Verify joins, observed effects and the predeclared decision rule, without new inference."""
import json,statistics,hashlib
from pathlib import Path
from collections import Counter
here=Path(__file__).parent
def rows(name):return list(map(json.loads,(here/(name+'.jsonl')).read_text().splitlines()))
def index(name):
    items=rows(name)
    pairs={(r['text'],r['voice']):r for r in items}
    assert set(pairs)==keys and len(items)==len(keys)
    return pairs
plan=here/'plan.json'
assert hashlib.sha256(plan.read_bytes()).hexdigest()=='29678c811e296e60d592c5186e35f97da2ace6fd11adab027d87246663d9a7e0'
config=json.loads(plan.read_text())
q=dict([config['development'],*config['heldout']])
keys={(t,v) for t in q for v in config['voices']}
decoded,paired,live=map(index,['decoded','paired','live'])
assert len(rows('typed'))==len(q)==len(set(r['text'] for r in rows('typed')))
for r in rows('typed'):
    assert r['steps']==[['go','wikipedia.org'],['search',q[r['text']]]]
    assert r['browser']['received']==['/wiki','/wiki/find?'+q[r['text']]]
summary=Counter()
cost=[]
for k,r in paired.items():
    t,v=k
    assert r['heard']==decoded[k]['original'] and r['typed']==r['want']
    a=live[k]
    assert a['matched'] and a['expected']==a['actual']
    if r['before'] in ('exact','wrong'):
        log=r['receiver']
        assert log.get('actual',log.get('received'))==['/wiki','/wiki/find?'+r['first'][1][1]]
    if r['after']=='hold':
        assert not a['initial'] and a['decision']=='clarify'
    else:
        assert a['decision']=='sent' and a['initial']==a['actual']
    if t==config['development'][0]:
        assert a['response']=='cancel' and not a['actual']
        continue
    cost.append(decoded[k]['slow_ms'])
    for mode in ('before','after'):summary[mode+'_'+r[mode]]+=1
    summary['typed_rescues']+=int(a['response']=='typed')
    assert not (r['after']=='wrong' and r['before']!='wrong')
    if r['before']=='exact':assert r['after']=='exact'
assert summary['after_wrong']<summary['before_wrong'] and summary['after_exact']>0
summary['after_wrong']+=0
summary['median_extra_ms']=statistics.median(cost)
labels=json.loads((here/'necessity.json').read_text())
for file,digest in labels['source_hashes'].items():
    assert hashlib.sha256((Path('results/final/journey')/file).read_bytes()).hexdigest()==digest
counts=sum((Counter({k:v for k,v in c.items() if isinstance(v,int)}) for c in labels['summary'].values()),Counter())
assert counts['jobs']==384 and counts['snapshots']==110 and counts['approval_prompts']==220
assert counts['avoidable_document']==30 and counts['avoidable_status']==6
assert counts['avoidable_on_finished']==6 and counts['finished']==100
print(json.dumps(dict(heldout=summary,necessity=counts),indent=2))
