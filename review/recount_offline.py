"""Read-only recount. No imports from the routing or receiver implementations."""
from pathlib import Path
import json,re
from collections import Counter,defaultdict

root=Path(__file__).resolve().parents[1]
def rows(path):
    return list(map(json.loads,path.read_text().splitlines()))
def read(path):return json.loads(path.read_text())
def discovery():
    d=root/'field/studio'
    tasks={t['id']:t for t in read(d/'manifest.json')}
    raw={r['unit']:r for p in (d/'raw').glob('*.jsonl') for r in rows(p) if r['arm']=='full'}
    assert len(tasks)==176 and tasks.keys()==raw.keys()
    counts=defaultdict(Counter)
    cost=defaultdict(Counter)
    seen=set()
    for x in rows(d/'online.jsonl'):
        u=x['unit']
        pair=(x['schedule'],u)
        assert pair not in seen
        seen.add(pair)
        source=raw[u]
        target=source['inspect'][-1]
        assert target==x['found']
        for policy,hint in x['hints'].items():
            path=source['after']['order']
            if hint:path=[hint]+[v for v in path if v!=hint]
            n=path.index(target)+1
            assert n==x['reads'][policy]
            counts[x['schedule']+'/'+policy].update(n=1,first=int(n==1),two=int(n<=2),reads=n)
            if x['schedule']=='mixed':cost[tasks[u]['app']][policy]+=n
    assert len(seen)==352 and counts==read(d/'online.json')
    budget=defaultdict(Counter)
    seen=set()
    for policy,u,path,found in rows(d/'budget.jsonl'):
        assert (policy,u) not in seen and path and len(set(path))==len(path)
        seen.add((policy,u))
        goal=raw[u]['inspect'][-1]
        assert (goal in path)==found and goal not in path[:-1]
        assert set(path)<=set(raw[u]['after']['order'])
        budget[policy].update(n=1,found=int(found),reads=len(path),missed=int(not found))
    assert len(seen)==528 and budget==read(d/'budget.json')
    return dict(mixed_reads_per_app=cost,budget=budget)
def language():
    d=root/'field/locale'
    decks={(r['app'],r['locale']):[i for _,i in r['deck']] for f in d.glob('palettes-*.json') for r in read(f)}
    counts=defaultdict(Counter)
    for app,lang,answers in rows(d/'cross.jsonl'):
        ids=decks.pop((app,lang))
        assert len(answers)==18
        for goal,position in enumerate(answers):
            assert position==-1 or 0<=position<len(ids)
            if position==-1:result='hold' if goal in ids else 'absent_hold'
            else:result='right' if ids[position]==goal else 'wrong'
            for name in (app,'all'):counts[name][result]+=1
    assert not decks and counts==read(d/'cross.json')
    return counts['all']
def storage():
    d=root/'field/reportflow'
    cases=rows(d/'file_limit.jsonl')
    assert len(cases)==10 and {(r['mode'],r['cap']) for r in cases}=={(m,c) for m in ('delete','wal') for c in (4096,16384,32768,49152,262144)}
    for r in cases:
        assert r['initial']==dict(used=0,effects=[['original',15]])
        assert r['final']==dict(used=1,effects=[['original',15],['second',32768]])
        ok=r['outcome']=='ok'
        assert r['reopened']==r['final' if ok else 'initial']
        assert r['reconcile']==('recorded' if ok else 'ok')
    epochs=rows(d/'generations.jsonl')
    assert len(epochs)==5
    for n,r in enumerate(epochs,1):
        assert r['epoch']==n and r['holds']==['held']*6 and r['old']=='unapproved'
        assert r['notes']==[[i,'note'+str(i)] for i in range(1,n+1)]
        assert r['used']==[['valid'+str(i)] for i in range(1,n+1)]
    return Counter(r['outcome'] for r in cases)
if __name__=='__main__':
    if not __debug__:raise ValueError()
    register=(root/'review/TRACKER.md').read_text()
    entries=re.findall(r'^\| (\d+) \| [^|]+ \| ([^|]+) \|',register,re.M)
    assert sorted(int(i) for i,s in entries)==list(range(1,63))
    print(json.dumps(dict(discovery=discovery(),language=language(),storage=storage(),tracker=Counter(s for i,s in entries)),indent=2))
