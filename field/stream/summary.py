from pathlib import Path
from collections import Counter
from statistics import median
import sys,json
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
            result=b if b!=None else a
            c.update(n=1,exact=int(a==first),success=int(result==target),
                     wrong=int(result not in ('ask',target)),excess=int(a=='ask' and first!='ask'))
        assert c==counts[arm][family]
    total=Counter()
    for name in ('point','point2','point3'):total.update(counts[arm][name])
    print(arm,counts[arm]['preview'],dict(total))
    for phase in ('cold','warm'):
        block=[r for r in passes if r['arm']==arm and r['phase']==phase]
        assert sorted(r['i'] for r in block)==[0,1,2]
        print(phase,*[round(median(r[k] for r in block)/1e6,2) for k in ('latency','wall','cpu')],max(r['peak'] for r in block))
