"""Join independently authored annotations to the sealed observation trace only after the read."""
from collections import Counter,defaultdict
from pathlib import Path
from hashlib import sha256
import json
import sys

HERE=Path(__file__).resolve().parent
STATIC=HERE/'static'
NAMES=('text','attribute','direct','ax')
ROLES=('literal','ax','ax_conventions')
EQUIVALENT={'image':'img','presentation':'none'}
def clean(x):return ' '.join(x.split()) if isinstance(x,str) else None


def candidates(entry):
    if entry is None:return {},'no_dom'
    dom,options=entry
    usable=[n for n in options if n['ignored'] is False]
    if len(usable)==1:
        ax=usable[0]
        status='present'
    else:
        ax={}
        status=('ambiguous' if usable else 'ignored' if options else 'absent')
    return dict(text=clean(dom['text']) if dom['visible'] else None,attribute=clean(dom['attribute']),
        direct=clean(dom['direct']),literal=((clean(dom['role']) or '').split() or [None])[0],
        role=clean(ax.get('role')),name=clean(ax.get('name'))),status


def value(result,kind,route):
    return result.get(kind if route in ('ax','ax_conventions') else route)


def convention(token):
    if token is None:return None
    x=token.lower()
    return EQUIVALENT.get(x,x)


def observe(folder):
    session=json.loads((folder/'session.json').read_text())
    index=json.loads((STATIC/'inventory.json').read_text())
    assert len(index)==len(session['files'])==32
    expected={}
    records={}
    for line in (STATIC/'oracle.jsonl').read_text().splitlines():
        key,kind,answer,tag=json.loads(line)
        assert key not in expected
        expected[key]=(kind,clean(answer),tag)
    for f in sorted(folder.glob('part*.jsonl')):
        for line in f.read_text().splitlines():
            key,dom,ax=json.loads(line)
            assert key in expected and key not in records and dom['tag']==expected[key][2]
            records[key]=(dom,ax)
    for item in index:
        k=item['file']
        assert sum(x.split('-')[0]==k for x in expected)==item['n_kept']
        assert sum(x.split('-')[0]==k for x in records)==session['files'][k]['dom_cases']
    return session,index,expected,records


def analyze(folder):
    session,index,expected,observations=observe(folder)
    dynamic={x['file'] for x in index if x['potentially_dynamic']}
    results=defaultdict(Counter)
    files=defaultdict(lambda:defaultdict(Counter))
    doc=defaultdict(dict)
    availability=defaultdict(Counter)
    wrong=defaultdict(list)
    contrast=defaultdict(Counter)
    for key,(kind,answer,tag) in expected.items():
        part=key.split('-')[0]
        readings,situation=candidates(observations.get(key))
        availability[kind].update([situation])
        marks={}
        for r in NAMES if kind=='name' else ROLES:
            measure=value(readings,kind,r)
            matched=measure==answer if r!='ax_conventions' else convention(measure)==convention(answer)
            mark='missing' if measure is None else 'correct' if matched else 'wrong'
            route=kind+'_'+r
            marks[r]=mark
            for counter in (results[route],files[part][route]):
                counter.update([mark,'total'])
                counter.update(empty_gold=int(answer==''),empty_exact=int(answer=='' and matched),
                  dynamic=int(part in dynamic),dynamic_correct=int(part in dynamic and matched))
            if mark!='correct':wrong[route].append(key)
        alt='direct' if kind=='name' else 'literal'
        contrast[kind].update([marks['ax']+'_vs_'+marks[alt]])
        if kind=='name':doc[part][key]=(answer,readings)
    queries=[]
    summaries=defaultdict(Counter)
    for part,rows in sorted(doc.items()):
        for question in sorted({x[0] for x in rows.values()}-{'',None}):
            matches=sorted(k for k,v in rows.items() if v[0]==question)
            tied=len(matches)>1
            # A frozen clarification chooses the last source-order target on ties.
            intended=matches[-1]
            decisions={}
            for r in NAMES:
                measured={k:value(v[1],'name',r) for k,v in rows.items()}
                seen=sorted(k for k,v in measured.items() if v==question)
                for strict in (False,True):
                    name=r+('_complete' if strict else '_eager')
                    incomplete=any(v is None for v in measured.values())
                    ask=len(seen)!=1 or (strict and incomplete)
                    named=(intended if intended in observations else None) if ask else seen[0]
                    unsafe=not ask and (tied or named!=intended)
                    exact=named==intended and not unsafe
                    summaries[name].update(n=1,unique=not tied,tie=tied,
                        first_exact=(ask and tied) or (not ask and exact),
                        correct_immediate=not ask and exact,unneeded=ask and not tied,
                        required=ask and tied,guess=not ask and tied,bad_first=unsafe,
                        wrong_object=named is not None and named!=intended,missing_target=named is None,
                        no_candidate=not seen,incomplete=incomplete,finished=exact)
                    decisions[name]=[seen,ask,named]
            queries.append([part,question,matches,intended,decisions])
    data=dict(browser=session['chromium'],blocked_resource_requests=session['attempts'],cases=len(expected),
              observed=len(observations),availability=availability,results=results,documents=files,
              contrast=contrast,exceptions=wrong,selection=summaries)
    return data,queries


if __name__=='__main__':
    if not __debug__:raise RuntimeError('use assertions')
    results,queries=analyze(Path(sys.argv[1]))
    with Path(sys.argv[2]).open('x') as f:
        for q in queries:print(json.dumps(q,ensure_ascii=False,separators=(',',':'),sort_keys=True),file=f)
    print(json.dumps(results,sort_keys=True,indent=1))
