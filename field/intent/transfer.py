"""Retrospective first turns. No closed sets, training or delivery."""
from collections import Counter,defaultdict
import json
from pathlib import Path
import re
import sys
from compare import series,former
from interpreter import decide,normalize,Intent
from sources import load

READERS=('rule','relations','language','past')


def classify(row,reader):
    if reader!='past':return decide(row,reader)
    t=normalize(row['said'])
    if re.search(r'\bi (?:was on|had|visited|opened|clicked|viewed) (?:just )?before this(?: one)?$',t):
        return decide(row,'typed',Intent('distinct',-1))
    return decide(row,'language')


def known():
    for name in ('point','point2','point3'):
        rows,truth,outputs,_=load(name)
        for row,want,old in zip(rows,truth,outputs['code'],strict=True):
            yield name,row['id'],row,want,old
    for source,fn in (('regression',former),('contrast',series)):
        for k,s,f,row,op,want,*_ in fn():
            yield source,k,row,want,None


def run():
    counts=defaultdict(Counter)
    rows=[]
    for source,k,row,want,old in known():
        replies=[]
        for method in READERS:
            got,_=classify(row,method)
            if method=='rule' and old is not None:assert got==old,(k,got,old)
            stats=Counter(n=1,pick=type(want) is int,ask=want=='ask',must_hold=want=='hold',
                    exact=got==want,target=got==want and type(got) is int,needed=got==want=='ask',
                    unnecessary=got=='ask' and want!='ask',hold=got==want=='hold',
                    overheld=got=='hold' and want!='hold',guessed=want=='ask' and type(got) is int,
                    wrong_id=want!='ask' and type(got) is int and got!=want,
                    wrong=type(got) is int and got!=want)
            assert sum(stats[x] for x in ('exact','wrong','unnecessary','overheld'))==1
            counts[source+'/'+method].update(stats)
            if source.startswith('point'):counts['three/'+method].update(stats)
            replies.append(got)
        rows.append([source,k,want,*replies])
    assert len(rows)==1006
    return dict(readers=READERS,counts=counts),rows


if __name__=='__main__':
    path=Path(sys.argv[1])
    report,rows=run()
    for suffix,data in (('.json',json.dumps(report,indent=1,sort_keys=True)+'\n'),
                        ('.jsonl',''.join(json.dumps(r,separators=(',',':'))+'\n' for r in rows))):
        f=path.with_suffix(suffix)
        if sys.argv[2:]==['--check']:assert f.read_text()==data,f
        else:
            with f.open('x') as stream:stream.write(data)
    print(json.dumps({k:v for k,v in report['counts'].items() if k.startswith('three/')}))
