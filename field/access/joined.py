"""Compare dual observations with the same observations plus a scripted handoff epoch."""
import json
from pathlib import Path
import subprocess
import sys
import time
from provider import Twin
from diagnostic import HERE,require_private,isolated
from join import cases,Fixture,measure


class Calibrated(Twin):
    def off(self):
        for s in self.connections:s.send('Emulation.setFocusEmulationEnabled',{'enabled':False})


def producer(order):
    from playwright.sync_api import sync_playwright,TimeoutError
    Calibrated.timeout=TimeoutError
    with sync_playwright() as pw:
        br=pw.chromium.launch(executable_path='/usr/bin/chromium',headless=True,chromium_sandbox=True,
                              args=['--force-renderer-accessibility'])
        t=Calibrated(br,'standard',order)
        try:
            for line in sys.stdin:
                op,value=json.loads(line)
                if op=='end':return
                if op=='start':
                    reply=t.start()
                    t.off()
                    reply.update(before=t.snapshot(),chromium=br.version)
                elif op=='edit':
                    reply=t.edit(value)
                    if value=='navigation':
                        t.off()
                        reply['now']=t.snapshot()
                elif op=='inspect':
                    from watch import web
                    reply=web(t)
                elif op=='page':reply=t.page()
                elif op=='judge':reply=t.judge(value)
                else:raise ValueError(op)
                print(json.dumps(reply),flush=True)
        finally:
            t.close()
            br.close()


class Local(Fixture):
    def __init__(self,python,order):
        self.child=subprocess.Popen([python,'-B',__file__,'producer',str(order)],stdin=subprocess.PIPE,
                                    stdout=subprocess.PIPE,text=True)


def schedules(order):
    for i,k in enumerate(cases()):
        for drop in (False,True)[::(-1)**i]:
            for rule in ('dual','owner')[::(-1)**(order+int(drop)+i)]:yield k,drop,rule


def sample(r,app,order,case,drop,rule):
    from system import GLib,Incomplete,compare
    start=app.call('start')
    out=dict(start,order=order,drop=drop,route=rule,case=case,retried=0,again=False)
    timeout=time.monotonic()+4
    while True:
        try:
            first=r.read()
            v=first.observed
            if v['selected']==order and v['front'] and v['doc']=='left' and v['focus']==['editor'] and v['enabled'] and v['press']:break
        except (GLib.Error,Incomplete):pass
        if time.monotonic()>timeout:
            out['failure']='baseline'
            return out
        time.sleep(.035)
        out['retried']+=1
    out['first']=first.observed
    r.flush()
    mod=app.call('edit',case)
    out['changed']=mod
    time.sleep(.055)
    def latest():
        now,clock=measure(r,r.read)
        events.extend(r.flush())
        reason,meta=compare(first,now,events)
        out.update(events=meta,current=now.observed,poll=reason,read=clock)
        return reason
    events=[]
    try:
        why=latest()
        if why=='control':
            out.update(again=True,initial_view=out['current'])
            time.sleep(.300)
            why=latest()
    except (GLib.Error,Incomplete):
        why='unknown'
        out['events']=dict(total=len(events))
    if not why and not drop and (out['events']['lost_tab'] or out['events']['lost_field']):why='observed loss'
    if not why and rule=='owner' and start['epoch']!=mod['epoch']:why='ownership change'
    decision=app.call('page') if not why else dict(attempt=False,reply=False,reason=why)
    out.update(decision=decision,outcome=app.call('judge',decision['attempt']))
    try:out['after_selection']=r.read().observed['selected']
    except (GLib.Error,Incomplete):out['after_selection']=None
    return out


def block(python,order,dest):
    from system import Observer
    r=Observer()
    t=Local(python,order)
    try:
        with dest.open('x') as f:
            for task in schedules(order):
                row=sample(r,t,order,*task)
                print(json.dumps(row,separators=(',',':'),sort_keys=True),file=f,flush=True)
    finally:t.close()


def score(folder):
    from collections import defaultdict,Counter
    from score import exact
    cases={key:v=='preview' for key,v,_ in (s.split('\t') for s in (HERE/'cases.tsv').read_text().splitlines())}
    results=defaultdict(Counter)
    outcomes=[]
    reasons=Counter()
    for order in range(2):
        rows=map(json.loads,(folder/f'joined{order}.jsonl').read_text().splitlines())
        for (case,drop,arm),row in zip(schedules(order),rows,strict=True):
            assert (case,drop,arm,order)==tuple(row[k] for k in ('case','drop','route','order'))
            m=exact(row,cases[case])
            m.update(second_read=row['again'])
            reason=row.get('decision',{}).get('reason')
            if not m.get('exact'):outcomes.append([order,case,arm,drop,reason])
            reasons[reason or 'sent']+=1
            for k in ('all',arm,arm+('/drop' if drop else '/kept'),case):results[k].update(m)
    assert results['all']['n']==112
    return dict(results=results,reasons=reasons,differences=outcomes)


if __name__=='__main__':
    if not __debug__:raise RuntimeError('assertions required')
    if sys.argv[1]=='producer':
        require_private()
        producer(int(sys.argv[2]))
    elif sys.argv[1]=='observe':
        require_private()
        block(sys.argv[2],int(sys.argv[3]),Path(sys.argv[4]))
    elif sys.argv[1]=='--check':
        print(json.dumps(score(Path(sys.argv[2])),sort_keys=True,indent=1))
    else:
        folder=Path(sys.argv[1]).resolve()
        if HERE.parents[1] not in folder.parents:raise ValueError('lab destination required')
        folder.mkdir()
        for pos in range(2):
            isolated(['/usr/bin/python3','-B',__file__,'observe',sys.executable,str(pos),
                      str(folder/f'joined{pos}.jsonl')],seconds=350)
