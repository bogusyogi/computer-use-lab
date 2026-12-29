"""Cross-reference each provider dependency against a distinct observation."""
from collections import Counter,defaultdict
from dataclasses import replace
import json
from pathlib import Path
import sys
from compare import series
from interpreter import load_state,decide

EVENTS=('clean','lost','provisional','expired','document','stop','partial','unordered',
        'reversed','disabled','changed','unrelated','silent_rename')


def prepare(v,h,event,rid):
    b=v
    other=next(x for x in v.order if x!=rid)
    if event=='lost':h=replace(h,events=h.events[:-1])
    if event=='provisional':h=replace(h,events=h.events[:-1]+(replace(h.events[-1],confirmed=False),))
    if event=='expired':h=replace(h,deadline=2)
    if event=='document':
        b=replace(v,question=replace(v.question,scope=replace(v.question.scope,document='other')))
    if event=='stop':b=replace(v,question=replace(v.question,stop=v.question.stop+1))
    if event=='partial':b=replace(v,complete=False)
    if event=='unordered':b=replace(v,ordered=False)
    if event=='reversed':b=replace(v,order=v.order[::-1])
    if event in ('disabled','unrelated'):
        which=rid if event=='disabled' else other
        b=replace(v,controls=tuple(replace(c,enabled=False) if c.record==which else c for c in v.controls))
    if event=='changed':
        newer='object-900'
        b=replace(v,controls=tuple(replace(c,record=newer) if c.record==rid else c for c in v.controls),
                  order=tuple(newer if r==rid else r for r in v.order))
    # The observer records the new title even though the earlier wire view has no such field.
    return b,h


def expected(mode,event,stored,target,old_name,new_name):
    history=mode in ('visit','prior','relative','distinct')
    order=mode in ('screen','prior','relative')
    if event in ('lost','provisional','expired') and history:return 'hold'
    if event in ('document','stop','partial','disabled','changed'):return 'hold'
    if event=='unordered' and order:return 'hold'
    if event=='reversed' and order:
        if mode!='screen' or stored[stored.index(target)]!=stored[::-1][stored.index(target)]:return 'hold'
    if mode=='title' and old_name!=new_name:return 'hold'
    return target


def run():
    grouped=defaultdict(Counter)
    by_mode=defaultdict(Counter)
    totals=Counter()
    rows=[]
    for k,s,f,row,op,first,reply,n,target in series():
        if type(first) is not int:continue
        order=[o['n'] for o in row['screen']]
        old=row['screen'][order.index(target)]['text']
        a,h=load_state(row)
        obs=[]
        for event in EVENTS:
            b,log=prepare(a,h,event,'object-'+str(target))
            new=old if event!='silent_rename' else 'Changed'
            want=expected(op.mode,event,order,target,old,new)
            answer,_=decide(row,'typed',op,(a,b,log))
            score=Counter(n=1,permitted=type(want) is int,expected_hold=want=='hold',
                          valid_pick=type(want) is int and answer==want,
                          valid_hold=want=='hold' and answer=='hold',
                          wrong_candidate=type(answer) is int and answer!=want,
                          overheld=type(want) is int and answer=='hold',unexpected_question=answer=='ask')
            assert sum(score[k] for k in ('valid_pick','valid_hold','wrong_candidate','overheld','unexpected_question'))==1
            for counts in (grouped[event],by_mode[op.mode],totals):counts.update(score)
            obs.append([want,answer])
        rows.append([k,op.mode,old,'Changed',obs])
    assert len(rows)==368
    return dict(events=EVENTS,by_event=grouped,by_mode=by_mode,totals=totals),rows


if __name__=='__main__':
    p=Path(sys.argv[1])
    summary,rows=run()
    for suffix,data in (('.json',json.dumps(summary,indent=1,sort_keys=True)+'\n'),
                        ('.jsonl',''.join(json.dumps(r,separators=(',',':'))+'\n' for r in rows))):
        f=p.with_suffix(suffix)
        if sys.argv[2:]==['--check']:assert f.read_text()==data,f
        else:
            with f.open('x') as stream:stream.write(data)
    print(summary['totals'])
