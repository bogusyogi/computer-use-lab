"""How many tag reads are avoidable? All targets are icon previews. No network or app access."""
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
ORDERS=('display','trigram','wink','fusion','ideal')
CONDITIONS=('plain','count','stale','missing')
UPDATES=('stable','notified','gap')
CACHE=('blind','events','stamps','delta')
BUDGETS=(1,3,7)


def read(path):
    return [json.loads(s) for s in path.read_text().splitlines()]


def answer(found):
    return 'ask' if len(found)>1 else found[0] if found else 'absent'


def decide(request, order, tags, ticket, missing):
    names=[k.replace('-',' ') for k in request['items']]
    term=request['query']
    live_count=ticket[1] if ticket and ticket[0]=='now' else None
    direct=[i for i,t in enumerate(names,1) if t==term]
    found=direct[:]
    done=set(direct)
    touched=[]

    def judgement():
        if live_count==0:
            return 'absent' if not found else 'unknown'
        if len(found)>1 or live_count is not None and live_count>=2:
            return 'ask'
        if (live_count==1 and found) or len(done)==len(names):
            return answer(found)
        return 'unknown'

    for i in order:
        if judgement()!='unknown':
            break
        if i in done:
            continue
        touched.append(i)
        if i!=missing:
            done.add(i)
            if term in tags[request['items'][i-1]]:
                found.append(i)
    return judgement(),touched


def generation(query,items,prior,key,regime):
    current=dict(prior)
    changed=None
    if regime!='stable':
        if key['kind']=='tie':
            changed=key['eligible'][1]
            card=items[changed-1]
            current[card]=tuple(v for v in prior[card] if v!=query)
        else:
            changed=next(i for i in range(1,8) if i not in key['eligible'])
            card=items[changed-1]
            current[card]=prior[card]+(query,)
    rev={k:int(prior[k]!=current[k]) for k in items}
    epoch=1 if changed else 0
    events=[items[changed-1]] if regime=='notified' else []
    goal=answer([i for i,item in enumerate(items,1)
                 if query==item.replace('-',' ') or query in current[item]])
    return current,rev,epoch,events,goal


def reuse(query,items,prior,current,rev,epoch,events,mode):
    checks=0
    if mode=='blind':
        refresh=[]
    elif mode=='events':
        refresh=events
    elif mode=='stamps':
        checks=len(items)
        refresh=[k for k in items if rev[k]]
    elif mode=='delta':
        checks=1
        # A complete changed-ID set is assumed only when accompanied by a contiguous version.
        refresh=[] if not epoch else (events if events else items)
    else:
        raise ValueError(mode)
    items_now={k:current[k] if k in refresh else prior[k] for k in items}
    found=[i for i,k in enumerate(items,1) if query in (k.replace('-',' '),*items_now[k])]
    return [answer(found),[items.index(k)+1 for k in refresh],checks]


def evidence(path):
    frozen={r['id']:r for r in read(HERE/'key.jsonl')}
    masks={r['id']:r for r in read(HERE/'masks.jsonl')}
    hints={r[0]:[v[1] for v in r[1:]] for r in read(path/'suggestions.jsonl')}
    tags={k:tuple(' '.join(v.casefold().split()) for v in vals)
          for k,vals in json.loads((HERE/'tags.json').read_text()).items()}
    for task in read(HERE/'tasks.jsonl'):
        uid=task['id']
        key=frozen[uid]
        eligible=key['eligible']
        default=list(range(1,8))
        orders=[default]+[seq+[i for i in default if i not in seq] for seq in [*hints[uid],eligible]]
        observations=[]
        for order in orders:
            result=[]
            assert sorted(order)==default
            for kind in CONDITIONS:
                proof={'count':('now',len(eligible)),'stale':('older',(len(eligible)+1)%3)}.get(kind)
                masked=masks[uid]['critical'] if kind=='missing' else None
                result.append(decide(task,order,tags,proof,masked))
            assert result[2]==result[0]
            # Save stale separately as an equality assertion and retain its receipt in the raw row.
            observations.append(result)
        versions=[]
        for regime in UPDATES:
            term,items=task['query'],task['items']
            live,stamps,epoch,events,goal=generation(term,items,tags,key,regime)
            assert (regime=='stable')==(goal==key['first'])
            versions.append([goal,[reuse(term,items,tags,live,stamps,epoch,events,k) for k in CACHE]])
        yield dict(id=uid,reads=observations,catalogue=versions)


def measure(records):
    labels={k['id']:k for k in read(HERE/'key.jsonl')}
    assert [r['id'] for r in records]==list(labels)
    ctr=defaultdict(Counter)
    cache=defaultdict(Counter)
    for row in records:
        k=labels[row['id']]
        for method,results in zip(ORDERS,row['reads'],strict=True):
            for condition,(got,touched) in zip(CONDITIONS,results,strict=True):
                assert all(type(i) is int and 1<=i<=7 for i in touched) and len(set(touched))==len(touched)
                for cap in BUDGETS:
                    p=got if len(touched)<=cap else 'unknown'
                    for group in ('all',k['kind']):
                        c=ctr[method,condition,group,cap]
                        c.update(dict(n=1,reads=min(cap,len(touched)),counts=condition in ('count','stale'),
                                      right=p==k['first'],wrong=p!='unknown' and p!=k['first'],
                                      selected=type(p) is int,unknown=p=='unknown'))
        for regime,(want,decisions) in zip(UPDATES,row['catalogue'],strict=True):
            for route,(got,loaded,checks) in zip(CACHE,decisions,strict=True):
                c=cache[regime,route]
                c.update(dict(n=1,checks=checks,extra_tags=len(loaded),right=got==want,
                              wrong_action=type(got) is int and got!=want,
                              false_absence=got=='absent' and want!='absent',excess=got=='ask' and want!='ask'))
    for v in ctr.values():
        assert v['right']+v['wrong']+v['unknown']==v['n']
    for v in cache.values():
        assert v['right']+v['wrong_action']+v['false_absence']+v['excess']==v['n']==508
    all_trials={o:{s:{b:ctr[o,s,'all',b] for b in BUDGETS} for s in CONDITIONS} for o in ORDERS}
    by_label={o:{s:{k:ctr[o,s,k,7] for k in ('alias','name','tie','absent')} for s in ('plain','count')}
              for o in ORDERS}
    break_even={o:round((ctr[o,'plain','all',7]['reads']-ctr[o,'count','all',7]['reads'])/508,4) for o in ORDERS}
    return dict(decisions=all_trials,full_by_kind=by_label,
                read_savings_per_count=break_even,cache={s:{a:cache[s,a] for a in CACHE} for s in UPDATES})


if __name__=='__main__':
    root=Path(sys.argv[1])
    out=Path(sys.argv[2])
    if not out.is_dir():
        out.mkdir()
        rows=list(evidence(root))
        for start in range(0,len(rows),50):
            with (out/('group-%02d.jsonl'%(start//50))).open('x') as f:
                for r in rows[start:start+50]:
                    print(json.dumps(r,separators=(',',':')),file=f)
    data=[row for p in sorted(out.glob('group-*.jsonl')) for row in read(p)]
    print(json.dumps(measure(data),sort_keys=True,separators=(',',':')))
