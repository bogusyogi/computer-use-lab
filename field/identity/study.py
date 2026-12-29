"""Exhaust event pairs with an answer key independent of the provider predicates."""
import itertools
import json
from collections import Counter,defaultdict
from pathlib import Path
import sys
from observe import View,transition
from decision import compare,guard,SCOPE

BASE=Path(__file__).parent
PLAN=json.loads((BASE/'events.json').read_text())
DENY=PLAN['disallow']


def trace():
    for e in DENY:
        for cut in (0,1):
            yield (e,),cut
    pairs=[k for k in DENY if k!='quiet']
    for events in itertools.permutations(pairs,2):
        for cut in (0,1,2):
            yield events,cut


def flow(events,cut):
    v=View()
    snap=[v]
    for e in events:
        snap.append(transition(snap[-1],e))
    return v,snap[cut],snap[-1]


def grade(actual,expected):
    return ('permitted' if actual else 'lost') if expected else ('wrong' if actual else 'held')


def run():
    sums=defaultdict(lambda:defaultdict(Counter))
    slices=defaultdict(lambda:defaultdict(Counter))
    singles={}
    examples={}
    total=0
    for events,cut in trace():
        pinned,last,now=flow(events,cut)
        for route,delivery in itertools.product(PLAN['routes'],PLAN['delivery']):
            wanted=all(route not in DENY[k] for k in events)
            tag=('all_before' if cut==len(events) else 'all_after' if cut==0 else 'split')
            observations=compare(pinned,last,now,route,delivery,now!=pinned)
            total+=1
            for method,ok in observations.items():
                result=grade(ok,wanted)
                sums[route][method][result]+=1
                slices[delivery+'_'+tag][method][result]+=1
                if result=='wrong':
                    examples.setdefault(route+'/'+method,[list(events),cut,delivery])
                if len(events)==1 and delivery=='complete':
                    key='/'.join([route,events[0],tag])
                    singles.setdefault(key,{})[method]=result
    ablate={}
    for route,keys in SCOPE.items():
        ablate[route]={}
        for k in keys:
            misses=[]
            for e,invalid in DENY.items():
                v,_,end=flow([e],0)
                if route in invalid and guard(v,end,route,omit=k):
                    misses.append(e)
            ablate[route][k]=misses
    for name,summary in sums.items():
        exact=summary['conditional']
        assert not exact['lost'] and not exact['wrong']
        assert exact['permitted'] and exact['held']
        assert all(sum(v.values())==total//3 for v in summary.values())
    return dict(n=total,totals=sums,timing=slices,example_wrong=examples,omission=ablate,single=singles)


if __name__=='__main__':
    if '--smoke' in sys.argv:
        for e in ('focus_away_and_back','window_recreated_same_id','draft_changed','row_moved'):
            print(e,[guard(View(),transition(View(),e),r) for r in PLAN['routes']])
    else:
        print(json.dumps(run(),separators=(',',':')))
