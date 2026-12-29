"""Post hoc interventions. Compute new proposals only and compare them to stored receipts."""
from collections import Counter,defaultdict
import json
import sys
from pathlib import Path
from scoped import guarded,filtered,names,typed
from transfer import known
from evidence import EVENTS,prepare
from interpreter import load_state
from compare import series,former,score
from mixed import generate

HERE=Path(__file__).resolve().parent


def rows(path):
    return [json.loads(s) for s in (HERE/path).read_text().splitlines()]


def evidence():
    counts=defaultdict(Counter)
    raw=[]
    old=iter(rows('results/evidence.jsonl'))
    prior=Counter()
    for k,s,f,row,op,first,reply,n,target in series():
        if type(first) is not int:continue
        key,m,orig,other,saved=next(old)
        assert key==k and op.mode==m
        a,h=load_state(row)
        before=names(row['screen'])
        rid='object-'+str(target)
        assert before[rid]==orig
        answers=[]
        for event,(expected,reference) in zip(EVENTS,saved,strict=True):
            b,log=prepare(a,h,event,rid)
            current=before|({rid:other} if event=='silent_rename' else {})
            if event=='changed':current['object-900']=current.pop(rid)
            got=typed(row,op,a,b,log,before,current)
            if op.mode!='title':assert got==reference
            if got==reference:prior.update(same=1)
            else:prior.update(improved=got==expected,worse=got!=expected)
            answers.append(got)
            facts=Counter(n=1,permitted=type(expected) is int,expected_hold=expected=='hold',
                          valid_pick=type(expected) is int and got==expected,valid_hold=expected==got=='hold',
                          wrong=type(got) is int and got!=expected,overheld=type(expected) is int and got=='hold')
            for name in ('all',event):counts[name].update(facts)
        raw.append([k,answers])
    assert next(old,None) is None
    return dict(events=EVENTS,counts=counts,versus_frozen=prior),raw


def metrics(c,want,got):
    c.update(n=1,pick=type(want) is int,ambiguous=want=='ask',hold=want=='hold',
             exact=got==want,ok=type(got) is int and got==want,required=want==got=='ask',
             unnecessary=got=='ask' and want!='ask',excess_hold=got=='hold' and want!='hold',
             wrong=type(got) is int and got!=want,guesses=want=='ask' and type(got) is int)


def transfer():
    counts=defaultdict(Counter)
    all_rows=[]
    losses=[]
    paired=defaultdict(Counter)
    known_results=rows('results/transfer.jsonl')
    replies={k:(b,r) for fn in (series,former) for k,s,f,x,i,a,r,n,b in fn()}
    saved={k:ob for tag in ('regression','contrast') for k,s,f,a,b,ob in rows('results/'+tag+'.jsonl')}
    for pair,old in zip(known(),known_results,strict=True):
        source,k,row,want,_=pair
        assert [source,k,want]==old[:3]
        got=guarded(row)
        second=None
        if source in ('regression','contrast'):
            assert old[3:6]==[x[0] for x in saved[k][:3]]
            target,reply=replies[k]
            if got=='ask' and reply:second=guarded(row|{'said':reply})
            paired[source].update(score(want,target,got,second))
        for group in [source]+(['three'] if source.startswith('point') else []):
            metrics(counts[group],want,got)
        if got!=want and type(got) is int and (old[4]==want or old[5]==want):
            losses.append([source,k,want,old[4],old[5],got])
        all_rows.append([source,k,want,got,second])
    return dict(first=counts,paired=paired,new_wrong_vs_either=losses),all_rows


def mixed():
    counts=defaultdict(Counter)
    raw=[]
    readers=('rule','relations','language','guarded','projected')
    from transfer import classify
    for (key,row),saved in zip(generate(),rows('mixed.jsonl'),strict=True):
        assert key==saved
        i,f,text,m,kind,rank,gold=key
        values=[classify(row,v)[0] for v in readers[:3]]+[guarded(row),filtered(row)]
        for name,got in zip(readers,values):
            metrics(counts[name],gold,got)
            metrics(counts[name+'/'+f],gold,got)
        roles={o['n']:o['kind'] for o in row['screen']}
        first=next(iter(roles))
        missing=filtered(row,complete=False)
        changed=filtered(row,changed=roles|{first:'divider'})
        metrics(counts['missing'],'hold',missing)
        metrics(counts['changed'],'hold',changed)
        raw.append([i,f,gold,*values,missing,changed])
    return dict(readers=readers,counts=counts),raw


if __name__=='__main__':
    if not __debug__:raise ValueError('requires assertions')
    path=Path(sys.argv[1])
    for name,fn in (('guard',transfer),('titles',evidence),('groups',mixed)):
        result,r=fn()
        for suffix,data in (('.json',json.dumps(result,indent=1,sort_keys=True)+'\n'),
                         ('.jsonl',''.join(json.dumps(v,separators=(',',':'))+'\n' for v in r))):
            f=path/(name+suffix)
            if sys.argv[2:]==['--check']:assert f.read_text()==data,f
            else:
                with f.open('x') as stream:stream.write(data)
        print(name,len(r))
