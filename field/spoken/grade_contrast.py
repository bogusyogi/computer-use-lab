"""Recount without speech libraries or a browser. Run in field/spoken."""
import json,statistics
from pathlib import Path
from repair import repair
from contrast import cases, VOICES
conditions=('clean','noise','overlap','cut')
modes=('typed','broad','grammar','agreement','repair')
groups={}
times={'grammar':[],'broad':[]}
for v in VOICES:
    rows=list(map(json.loads,(Path(__file__).parent/f'contrast-{v}.jsonl').read_text().splitlines()))
    assert [(r['voice'],r['case'],r['condition']) for r in rows]==[
        (v,i,c) for i in range(len(cases)) for c in conditions]
    pages=iter(map(json.loads,(Path(__file__).parent/f'page-{v}.jsonl').read_text().splitlines()))
    for r in rows:
        for m in times:
            times[m].append((r[m]['ready_ns']+r[m]['decode_ns'])/1e6)
        for m in modes:
            if m=='typed' and r['condition']!='clean':
                continue
            i,c,mode,goal,text,out,asked,result=next(pages)
            assert (i,c,mode)==(r['case'],r['condition'],m)
            assert goal==('hold' if c=='cut' else cases[i][0])
            g,b=[' '.join(r[k]['text'].lower().split()) for k in ('grammar','broad')]
            assert text==dict(repair=repair(g),typed=cases[i][1],grammar=g,broad=b,agreement=g if g==b else '')[m]
            assert result=={'other':'Gold','hold':'Blue','stop':'Blue'}[out]
            wrong=out=='stop' or (goal!='other' and result!='Blue')
            success=(result=='Gold' if goal=='other' else
                     out=='hold' and (goal=='hold' or asked))
            groups.setdefault((m,c),[]).append((success,wrong,goal=='other' and asked,
                                               goal=='other',goal=='ask' and asked,goal=='ask'))
    assert next(pages,None) is None
print('mode condition n success wrong extra clear asked ambiguous')
for key,vals in sorted(groups.items()):
    print(*key,len(vals),*map(sum,zip(*vals)))
for m,vals in times.items():
    print(m,'median cold ms',round(statistics.median(vals),1))
