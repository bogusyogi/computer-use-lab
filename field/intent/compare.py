"""Score candidate identity and avoidable questions. No application inputs or effects."""
from collections import Counter,defaultdict
from pathlib import Path
import json
import random
import sys
from contrast import ORD,freeze
from interpreter import decide, Intent

BASE=Path(__file__).resolve().parent
OLD=BASE.parent/'holdout'
ARMS=('rule','relations','language','typed')
KEYS=('first_exact','success','wrong','excess','required_asked','hold_exact')


def series():
    data=freeze()
    for name,rows in data.items():
        assert rows==[json.loads(s) for s in (BASE/(name+'.jsonl')).read_text().splitlines()]
    for words,answer in zip(data['language'],data['labels'],strict=True):
        k,s,said=words
        key,f,m,n,title,first,reply,final=answer
        assert k==key
        row=data['scenes'][s] | {'said':said}
        if reply is None and type(final) is int:
            reply=1+next(j for j,o in enumerate(row['screen']) if o['n']==final)
        response=f'Open the {ORD[reply]} one.' if reply else None
        yield k,s,f,row,Intent(m,n,title),first,response,reply,final


def former():
    def rows(name):
        return {z['id']:z for p in sorted(OLD.glob(name+'-*.jsonl')) for z in map(json.loads,p.read_text().splitlines())}
    tasks,labels=rows('tasks'),rows('answers')
    assert len(tasks)==214 and tasks.keys()==labels.keys()
    for k,task in tasks.items():
        x=labels[k]
        yield k,x['source'],x['family'],task,None,x['first'],x['reply'],None,x['target']


def run(cases,methods):
    data=[]
    for k,scene,f,row,op,first,reply,n,final in cases:
        observed=[]
        ids={o['n'] for o in row['screen']}
        for method in methods:
            a,source=decide(row,method,op)
            b=None
            if a=='ask' and reply is not None:
                b,_=decide(row|{'said':reply},method,Intent('screen',n) if n else None)
            assert a in ids|{'ask','hold'} and b in ids|{'ask','hold',None}
            observed.append([a,b,source])
        data.append([k,scene,f,first,final,observed])
    return data


def score(want,final,a,b):
    need=want=='ask'
    negative=want=='hold'
    asked=a=='ask'
    assert (b is not None)==(asked and not negative)
    selected=b if b is not None else a
    wrong_id=type(selected) is int and selected!=final
    guessed=need and type(a) is int
    wrong=guessed or wrong_id
    success=type(selected) is int and final==selected and not guessed
    excess=int(asked and not need)+(b=='ask')
    held=negative and a=='hold'
    unresolved=selected in ('hold','ask') and not held
    assert sum((success,wrong,held,unresolved))==1
    return Counter(n=1,goal=not negative,first_exact=want==a,clear=type(want) is int,
        immediate=type(want) is int and want==a,ambiguous=need,absence=negative,
        required_asked=need and asked,guessed=guessed,wrong=wrong,wrong_id=wrong_id,
        questions=int(asked)+(b=='ask'),unneeded=asked and not need,repeated=b=='ask',
        success=success,hold_exact=held,unresolved=unresolved,excess=excess,
        failed_excess=0 if success else excess,success_excess=excess if success else 0)


def paired(groups):
    seed=random.Random(77821)
    deltas=list(groups.values())
    n=len(deltas)
    samples=[[] for k in KEYS]
    for _ in range(5000):
        chosen=seed.choices(deltas,k=n)
        cols=list(map(sum,zip(*chosen)))
        for bucket,diff in zip(samples,cols[1:]):
            bucket.append(100*diff/cols[0])
    totals=list(map(sum,zip(*deltas)))
    out={}
    for k,x,z in zip(KEYS,samples,totals[1:]):
        x.sort()
        out[k]=[round(v,3) for v in (100*z/totals[0],x[124],x[4874])]
    return dict(source_groups=n,paired_pp=out)


def grade(data,methods,known):
    totals=defaultdict(Counter)
    family=defaultdict(Counter)
    diffs={m:defaultdict(lambda:[0]*(len(KEYS)+1)) for m in methods[1:]}
    saved={}
    if known:
        for m,old in (('rule','rules'),('relations','relations')):
            saved[m]={k:(v,w) for k,v,w in json.loads((OLD/'raw'/(old+'.json')).read_text())}
    for k,s,f,want,final,observations in data:
        assert len(observations)==len(methods)
        for m,(a,b,source) in zip(methods,observations):
            if m in saved:assert saved[m][k]==(a,b),(m,k,a,b)
            r=score(want,final,a,b)
            totals[m].update(r)
            family[f+'/'+m].update(r)
            if m=='rule':reference=r
            else:
                delta=diffs[m][s]
                delta[0]+=1
                for i,key in enumerate(KEYS,1):
                    delta[i]+=r[key]-reference[key]
    for counts in totals.values():
        assert counts['required_asked']+counts['excess']==counts['questions']
        counts['excess_per_finish']=round(counts['excess']/counts['success'],6) if counts['success'] else None
    return dict(rows=len(data),arms=totals,families=family,versus_rule={m:paired(groups) for m,groups in diffs.items()})


def output(folder,check):
    def file(name,data):
        p=folder/name
        if check:assert p.read_text()==data,p
        else:
            with p.open('x') as h:h.write(data)
    if not check:folder.mkdir()
    for name,cases,methods in (('contrast',series(),ARMS),('regression',former(),ARMS[:-1])):
        data=run(cases,methods)
        result=grade(data,methods,name=='regression')
        file(name+'.jsonl',''.join(json.dumps(r,separators=(',',':'))+'\n' for r in data))
        file(name+'.json',json.dumps(result,indent=1,sort_keys=True)+'\n')
        print(name,json.dumps(result['arms'],sort_keys=True))


if __name__=='__main__':
    if not __debug__:raise ValueError('assertions required')
    output(Path(sys.argv[1]),sys.argv[2:]==['--check'])
