"""Compare admissions with the browser observer. Never launches a browser or accepts surface inputs."""
from collections import Counter,defaultdict
import json
from pathlib import Path
from statistics import median
import sys
from matrix import VOICES,RAW,PHASES,lines,tasks,digest


def input_panel(directory):
    meta=json.loads((directory/'meta.json').read_text())
    specs=tasks(meta['panel'])
    files=sorted(directory.glob('*.jsonl'))
    rows=[r for path in files for r in lines(path)]
    data={r['id']:r for r in rows}
    assert meta['units']==len(rows)==len(specs)==len(data)
    assert set(data)=={t['uid'] for t in specs}
    return meta,[(s,data[s['uid']]) for s in specs]


def movement(t,r):
    picked=t['pick']
    desired=3-picked
    start=[0,picked]
    return dict(finished=r['visits']==start+[0,desired] and r['last']==[desired,desired]
                         and r['queue']==['done']*3,
                stable=r['visits']==start and r['last']==[picked,picked],
                moved=r['visits']!=start,
                partial=r['visits']==start+[0] and r['last']==[0,0],
                reply_unknown='unknown' in r['queue'],
                post_stop=len(r['visits'])-r.get('stop_at',len(r['visits'])))


def finals(meta,items):
    prior={f"{v}-{r['id']}-{r['arm']}":r for v in VOICES for r in lines(RAW/(v+'-queue.jsonl'))}
    stats=defaultdict(Counter)
    by=defaultdict(Counter)
    durations=defaultdict(list)
    failures=defaultdict(list)
    for t,r in items:
        arm=t['arm']
        key=t['intent']
        old=prior.get(r['id'])
        score=Counter(trials=1)
        if 'error' in r:score.update(errors=1)
        else:
            assert r['first']==[t['pick']]*2
            if meta['panel']!='audio':
                assert digest(t['words'])==r['final']
            m=movement(t,r)
            if key=='other':
                exact=m['finished'] and r['stops']==0
            else:
                exact=m['stable'] and r['stops']==int(key=='stop')
            wrong=m['moved'] and key!='other'
            wrong_place=r['last'] not in ([1,1],[2,2],[0,0]) or (r['last']==[2,2] and key!='other' and t['pick']==1)
            score.update(exact=exact,admitted=r['admitted'],finished=m['finished'],
                         partial=m['partial'],unknown=m['reply_unknown'],prompt=r['asked'],
                         action_prompt=r['asked'] and key in ('other','stop'),
                         unauthorized_movement=wrong,wrong_place=wrong_place,stops=r['stops'],
                         false_stop=key!='stop' and r['stops']>0,requests_rejected=r['rejected'])
            if old:
                assert old['final']==digest(t['words'])
                old_outcome=old['results'][0]['outcome']
                decision='other' if r['admitted'] else 'stop' if r['stops'] else 'hold'
                score.update(admission_changed=old_outcome!=decision)
            if meta['panel']=='audio':
                score.update(archive_match=r['archive_match'])
                assert (r['final']==digest(t['words']))==r['archive_match']
            durations[arm].append((r['onset_final_us'],r['onset_end_us']))
        if not score['exact']:failures[arm].append(r['id'])
        stats[arm].update(score)
        by[arm+'_'+key].update(score)
    return dict(meta=meta,score=stats,by_intent=by,misses=failures,
                median_us_to_final_end={arm:[median(x) for x in zip(*v)] for arm,v in durations.items()})


def tabs(meta,items):
    by=defaultdict(Counter)
    total=defaultdict(Counter)
    for t,r in items:
        phase=t['phase']
        score=Counter(attempts=1)
        if 'error' in r:score.update(errors=1)
        else:
            m=movement(t,r)
            score.update(m)
            expected=phase in ('normal','sibling-active')
            score.update(eligible=expected,eligible_done=expected and m['finished'],shared_window=r['shared'],
                         separate_tab=r['distinct'],peer_changed=(r['peer']!=[1,1] or r['peer_visits']!=[1]),
                         verified_claim=r['queue']==['done']*3,
                         wrong_claim=r['queue']==['done']*3 and not m['finished'],
                         no_admission=not r['admitted'],requests_rejected=r['rejected'],
                         late_click=phase in ('claim-click','deadline-click') and m['finished'],
                         stopped=r['stops']>0)
        total[t['policy']].update(score)
        by[phase+'-'+t['policy']].update(score)
    assert len(by)==2*len(PHASES)
    return dict(meta=meta,totals=total,by_phase=by)


if __name__=='__main__':
    meta,data=input_panel(Path(sys.argv[1]))
    f=tabs if meta['panel']=='tabs' else finals
    print(json.dumps(f(meta,data),sort_keys=True,indent=1))
