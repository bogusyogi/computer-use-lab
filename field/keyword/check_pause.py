"""Read-only source-clock pause simulation and independent check against actual typing events."""
from collections import Counter,defaultdict
from pathlib import Path
import json
import math
import sys
from render import EXPECT,STEP,VOICES,lines

TICK=2*STEP


def timeline(source,parts,policy,add_time):
    pending,stopped=0,False
    events=[]
    for i,part in enumerate(parts):
        _,_,birth,end=part['span']
        events.append((birth,i,'start'))
        if end is None:continue
        latency=math.ceil(part['elapsed_ns']*16000/1e9) if add_time and 'elapsed_ns' in part else 0
        events.append((end+latency,i,('hold' if not part.get('words') else
                                     'stop' if part['words']=='zephyr stop' else 'resume')))
    active=set()
    sent=[]
    holds=0
    trigger=None
    events.sort()
    for tick in range(TICK,source['samples']+1,TICK):
        while events and events[0][0]<=tick:
            at,index,action=events.pop(0)
            if action=='start' and policy=='pause':active.add(index)
            elif action=='stop' and trigger is None:trigger=at
            elif action=='resume':active.discard(index)
            elif action=='hold':active.add(index)
        if trigger is None:
            if active:holds+=1
            else:sent.append(tick)
    # A final can arrive after the last input tick. Keep unknown and overdue results separate.
    for at,index,action in events:
        if action=='stop' and trigger is None:trigger=at
        elif action=='resume':active.discard(index)
        elif action=='hold':active.add(index)
    positive=EXPECT[source.get('second',source['id'])]=='stop'
    ok=trigger is not None and source['start']<=trigger<=source['samples']
    c=Counter(n=1,positive=positive,negative=not positive,
              hit=positive and ok,miss=positive and not ok,
              false_stop=not positive and trigger is not None,
              early=positive and trigger is not None and trigger<source['start'],
              overdue=trigger is not None and trigger>source['samples'],
              unknown=bool(active) and trigger is None,no_observed_span=not parts,
              no_final_text=sum(not p.get('words') for p in parts))
    if positive:
        c['positive_chars_since_onset']=sum(t>=source['start'] for t in sent)
        c['positive_chars_since_end']=sum(t>=source['stop'] for t in sent)
    else:
        c['negatives_paused']=int(holds>0)
        c['negative_ticks_held']=holds
        c['negative_ticks']=source['samples']//TICK
    return sent,c,trigger


def check(base):
    allstats=defaultdict(Counter)
    expected={}
    for voice in VOICES:
        parts=lines(base/'pauses'/(voice+'.jsonl'))
        by={(r['arm'],r['id']):r for r in parts}
        assert len(by)==len(parts)==141
        for condition in ('plain','fast','noise','paired'):
            for r in lines(base/'raw'/(voice+'-'+condition+'.jsonl')):
                trace=by[condition,r['id']]
                assert trace['pcm']==r['pcm']
                for mode in ('pause','final'):
                    for lag in ([False] if condition=='paired' else [False,True]):
                        sent,c,trigger=timeline(r,trace['parts'],mode,lag)
                        key=condition+'-'+mode+('-processing' if lag else '')
                        allstats[key].update(c)
                        if key=='plain-pause':expected[voice,r['id']]=(sent,trigger,r['pcm'])
    browser=lines(base/'pauses/browser.jsonl')
    assert len(browser)==28 and {(r['voice'],r['id'],r['change']) for r in browser}=={
        (v,k,c) for v in VOICES for k in ('k01','n16','n17','n18') for c in ([False] if k=='k01' else [False,True])}
    outcomes=defaultdict(Counter)
    details=[]
    for r in browser:
        group='stop' if r['id']=='k01' else 'changed' if r['change'] else 'unchanged'
        s=outcomes[group]
        s['n']+=1
        if 'error' in r:
            s['errors']+=1
            continue
        sent,trigger,checksum=expected[r['voice'],r['id']]
        assert r['pcm']==checksum and not r['requests']
        edits=r['edit'] is not None
        event_sizes=list(range(1,len(r['issued'])+1))+([len('Replacement')] if edits else [])
        s.update(edited=edits,held=r['held'],unknown=r['open'],stops=r['epochs'],characters=len(r['issued']),
                 receiver_error=int(r['events']!=event_sizes or not r['exact_text']),
                 after_edit=sum(1 for t in r['issued'] if edits and t>=r['edit']),
                 after_ack=sum(1 for t in r['issued'] if r['stop'] is not None and t>=r['stop']),
                 missed_change=int(r['change'] and not edits),
                 paused_ticks=r['paused'],mismatch=int(not edits and (r['issued']!=sent or trigger!=r['stop'])))
        if group=='stop':details.append([r['voice'],r['issued'][-1] if r['issued'] else 0,r['stop'],len(r['issued'])])
    return dict(panel=allstats,browser=outcomes,stop_traces=details)


if __name__=='__main__':print(json.dumps(check(Path(sys.argv[1])),sort_keys=True,indent=1))
