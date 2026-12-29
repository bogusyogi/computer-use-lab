"""Recount projections and contrast observationally identical meanings. No reader calls."""
from collections import Counter,defaultdict
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent


def typed(revision,visible,goal):
    if revision!=1:
        return -1
    hits=[i for i,key in enumerate(visible) if key==goal]
    return hits[0] if len(hits)==1 else -1


def compare(root):
    load=lambda p:json.loads(p.read_text())
    ledgers=load(root/'summary.json')
    modes=ledgers['order']
    unique=defaultdict(Counter)
    grades=defaultdict(Counter)
    cases=[]
    totals=Counter()
    for source in sorted(HERE.glob('palettes-*.json')):
        choices=load(root/source.name.replace('palettes','choices'))
        for row,(app,lang,results) in zip(load(source),choices,strict=True):
            assert (row['app'],row['locale'])==(app,lang)
            assert len(results)==18
            vocab=dict(row['mapping'])
            cards=[x[0] for x in row['deck']]
            ids=[x[1] for x in row['deck']]
            assert len(ids)==len(set(ids))
            for goal,picks in enumerate(results):
                totals['attempts']+=1
                if goal in ids:
                    totals['seen']+=1
                predicted=dict(zip(modes,picks,strict=True))
                for arm,slot in predicted.items():
                    assert -1<=slot<len(ids)
                    if goal not in ids:
                        judgement='absent_hold' if slot<0 else 'absent_wrong'
                    else:
                        judgement='hold' if slot<0 else 'right' if ids[slot]==goal else 'wrong'
                    grades[arm][judgement]+=1
                i=predicted['includes']
                if i<0 or ids[i]!=goal or predicted['local']>=0:
                    continue
                assert -1 in vocab[cards[i]] and goal in vocab[cards[i]]
                ok=ids.copy()
                alternatives=ids.copy()
                alternatives[i]=-1
                joint={m:[predicted[m]]*2 for m in modes if m!='identifier'}
                # A fixed keyboard hint can distinguish neither observation.
                joint['unchanged_hint']=joint['local'][:]
                joint['hint_as_decision']=joint['includes'][:]
                joint['current_id']=[typed(1,x,goal) for x in (ok,alternatives)]
                joint['changed_id']=[typed(0,x,goal) for x in (ok,alternatives)]
                for m,(left,right) in joint.items():
                    unique[m].update(dict(n=1,hit=left==i,wrong_positive=left>=0 and left!=i,
                                          wrong_negative=right>=0,held_negative=right<0))
                cases.append([app,lang,goal,i,cards[i],list(joint.values())])
    for arm in modes:
        assert grades[arm]==ledgers['catalogues'][arm]['total']
    menus=ledgers['history']['menus']
    paired=[r for r in menus if r.get('aligned',True) and 'responses' in r
            and all(r['responses'][k]!='missing' for k in ('foreign','local'))]
    return dict(rows=cases,order=list(unique),outcomes=unique,counts=totals,
                paired=dict(n=len(paired),missing=len(menus)-len(paired),
                            scores={m:sum(r['responses'][m]==r['proxy'] for r in paired) for m in modes[:-1]}))


if __name__=='__main__':
    print(json.dumps(compare(Path(sys.argv[1])),separators=(',',':')))
