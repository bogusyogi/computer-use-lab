from pathlib import Path
from collections import Counter
from statistics import median
import sys,json
from quality import marks
from bench import rows,stimuli
if not __debug__:raise RuntimeError()
stimuli()
keys={('preview',x['id']):x for x in rows('answers')}
for suffix in ('','2','3'):
    path=Path(__file__).resolve().parents[2]/'requests'/('pointing'+suffix+'.jsonl')
    for x in map(json.loads,path.read_text().splitlines()):
        keys['point'+suffix,x['id']]=dict(first=x['want'],target=x['want'])
assert len(keys)==574
d=Path(sys.argv[1])
read=lambda p:list(map(json.loads,(d/p).read_text().splitlines()))
passes=read('passes.jsonl')
counts=json.loads((d/'counts.json').read_text())
assert len(passes)==18
for arm in ('rules','trigram','wink'):
    records=read(arm+'.jsonl')
    assert len(records)==len({tuple(r[:2]) for r in records})==574
    for family in ('preview','point','point2','point3'):
        c=Counter()
        for name,key,a,b,first,target in records:
            if name!=family:continue
            truth=keys[name,key]
            assert (first,target)==(truth['first'],truth['target'])
            c.update(marks(name,a,b,truth))
        assert c==counts[arm][family]
    total=Counter()
    for name in ('point','point2','point3'):total.update(counts[arm][name])
    print(arm,counts[arm]['preview'],dict(total))
    for phase in ('cold','warm'):
        block=[r for r in passes if r['arm']==arm and r['phase']==phase]
        assert sorted(r['i'] for r in block)==[0,1,2]
        print(phase,*[round(median(r[k] for r in block)/1e6,2) for k in ('latency','wall','cpu')],max(r['peak'] for r in block))
