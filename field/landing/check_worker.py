"""Reconcile the renderer traces and the host's release records, using standard Python only."""
from collections import Counter,defaultdict
import json
from pathlib import Path
import sys
from score import finals,input_panel,movement,tabs
from matrix import HERE,lines,tasks,digest


def by_id(file):
    data=lines(file)
    out={r['id']:r for r in data}
    assert len(out)==len(data)
    return out


def browser_check(row):
    if 'error' in row:return dict(errors=1)
    moved=row['visits']
    out=Counter(attempts=1)
    if row['peer_visits']:
        out['shared_and_distinct']=int(row['shared'] and row['distinct'])
        out['peer_changed']=int(row['peer_visits']!=[1] or row['peer']!=[1,1])
    assert not row['rejected']
    assert row['first']==[moved[1]]*2 and moved[0]==0
    if row['admitted']:
        issued=row['released']
        assert issued in ([0,0],[1,0],[1,1])
        out['released_back']=issued[0]
        out['released_link']=issued[1]
        assert all(b or state!='done' for b,state in zip(issued,row['queue'][1:]))
    else:
        assert not row['released']
    return out


def run(dest):
    recorded={}
    total=Counter()
    for panel in ['changes','tabs','edge','audio']:
        rows=by_id(dest/(panel+'.jsonl'))
        for r in rows.values():total.update(browser_check(r))
        recorded[panel]=rows
    detail={}
    for panel in ('audio','tabs'):
        meta,existing=input_panel(HERE/panel)
        assert set(recorded[panel])=={s['uid'] for s,_ in existing}
        pairs=[(s,recorded[panel][s['uid']]) for s,_ in existing]
        for s,r in pairs:
            if 'error' not in r:assert r['final']==digest(s['words'])
        detail[panel]=(tabs if panel=='tabs' else finals)(dict(panel=panel,source='integrated'),pairs)
    oldmeta,original=input_panel(HERE/'finals')
    lookup={uid:(a,b,q,r) for uid,a,b,q,r in lines(HERE/'delta.jsonl')}
    assert len(lookup)==len(original)==592
    flips={uid for uid,(a,b,q,r) in lookup.items() if a!=b or q!=r}
    assert set(recorded['changes'])==flips
    paired=Counter()
    merged=[]
    for t,old in original:
        uid=t['uid']
        a,b,q,r=lookup[uid]
        after=recorded['changes'].get(uid,old)
        def decision(row):
            return 'other' if row['admitted'] else 'stop' if row['stops'] else 'hold'
        assert decision(old)==a and bool(q)==old['asked']
        if 'error' not in after:
            assert decision(after)==b and bool(r)==after['asked'] and after['final']==old['final']
        if uid in flips:
            paired['new_browser']+=1
            paired['fixed_negative']+=int(t['intent']=='hold' and movement(t,after)['stable'])
            paired['lost_positive']+=int(t['intent']=='other' and movement(t,old)['finished'] and not movement(t,after)['finished'])
        merged.append((t,after))
    detail['projection']=finals(dict(panel='finals',new=len(flips),unchanged_reused=len(merged)-len(flips)),merged)
    edge=defaultdict(Counter)
    assert len(recorded['edge'])==8
    for cut in ('before-release','after-release'):
        for op in ('back','click'):
            for pick in (1,2):
                row=recorded['edge'][f'{cut}-{op}-{pick}']
                c=edge[cut+'-'+op]
                c.update(attempts=1)
                if 'error' in row:
                    c.update(errors=1)
                    continue
                m=movement(dict(pick=pick),row)
                c.update(m)
                c.update(row['running'])
                c['queue_held']+=int('not done' in row['queue'])
                c['stop_recorded']+=row['stops']
    return dict(observed=total,changed=paired,edge=edge,**detail)


if __name__=='__main__':
    print(json.dumps(run(Path(sys.argv[1])),indent=1,sort_keys=True))
