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
        folder=Path(__file__).resolve().parents[1]/'pointing'
        stage='reserved' if name=='point3' else 'development'
        saved=json.loads((folder/(stage+'.json')).read_text())['sets'][name]['rows']
        changed=json.loads((folder/('relations-'+stage+'.json')).read_text())[name]['changes']
        overlay={key:(base,revised) for key,_,base,revised in changed}
        for row,want,old,(key,y,record,*retrieval) in zip(rows,truth,outputs['code'],saved,strict=True):
            assert (key,y,record['code'])==(row['id'],want,old)
            current=record['current']
            base,relations=overlay.get(key,(current,current))
            assert base==current
            old=(old,current,relations)
            yield name,row['id'],row,want,old
    for source,fn in (('regression',former),('contrast',series)):
        for k,s,f,row,op,want,*_ in fn():
            yield source,k,row,want,None


def run():
    counts=defaultdict(Counter)
    rows=[]
    drift=[]
    for source,k,row,want,old in known():
        replies=[]
        if old is not None and old[0]!=old[1]:drift.append([source,k,*old[:2]])
        for method in READERS:
            got,_=classify(row,method)
            if old is not None and method in READERS[:2]:assert got==old[1+len(replies)],(k,got,old)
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
    return dict(readers=READERS,counts=counts,archived_rule_changes=drift),rows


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
