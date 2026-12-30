"""Grade proposals and count conflicting labels per transcript."""
from collections import defaultdict
import json
from polarity import HERE,VOICES,cases,fresh
from repair import repair

groups=defaultdict(list)
for v in VOICES:
    old=list(map(json.loads,(HERE/f'contrast-{v}.jsonl').read_text().splitlines()))
    rows=list(map(json.loads,(HERE/f'polarity-{v}.jsonl').read_text().splitlines()))
    assert len(rows)==4*(len(cases)+len(fresh))
    for k,(voice,i,c,sha,a,b) in enumerate(rows):
        assert (voice,i,c)==(v,k//4,('clean','noise','overlap','cut')[k%4])
        if i<len(cases):
            assert sha==old[k]['sha']
        assert len(sha)==64
        target=c!='cut' and (cases+fresh)[i][0]=='other'
        bucket='prior' if i<len(cases) else 'additional'
        for policy,key,accept in [('base',a,repair(a)),('expanded',b,repair(b)),
                                 ('both',(a,b),repair(a) and a==b)]:
            groups[bucket,policy].append((key,target,bool(accept),v,i,c))

print('set policy clear switched noncommands wrong shared_keys clear_at_risk')
for (bucket,policy),rows in groups.items():
    yes=[r for r in rows if r[1]]
    no=[r for r in rows if not r[1]]
    conflicts={r[0] for r in yes}&{r[0] for r in no}
    print(bucket,policy,len(yes),sum(r[2] for r in yes),len(no),sum(r[2] for r in no),
          len(conflicts),sum(r[0] in conflicts for r in yes))
    for key,_,accepted,v,i,c in no:
        if accepted:
            print('false',v,i,c,key)
for phase in ['before','after']:
    actual=list(map(json.loads,(HERE/f'stage_{phase}.jsonl').read_text().splitlines()))
    assert actual==[['unchanged','Gold',False],['replacement','Blue',False],
       ['away_back','Blue',False],['selection','Red',False],
       ['dismiss','Blue',phase=='before'],['relabel','Gold' if phase=='before' else 'Blue',False]]
    print(phase,'staged outcomes verified',len(actual))
