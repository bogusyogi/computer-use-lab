"""Controller outside both readers. Use only the disposable local two-page provider."""
from diagnostic import isolated,require_private,HERE
from pathlib import Path
import json
import resource
import select
import sys
import subprocess
import time

ROUTES=('page','system','signals','lease')
SETTINGS=('standard','off')


def cases():return [x.split('\t')[0] for x in (HERE/'cases.tsv').read_text().splitlines()]


def schedule(mode,pos):
    # Every condition re-establishes the pages and the grant. Alternate the order.
    offset=2*SETTINGS.index(mode)+pos
    for i,c in enumerate(cases()):
        for drop in (False,True)[::(-1)**(i+offset)]:
            ix=(i+offset+int(drop))%4
            for route in ROUTES[ix:]+ROUTES[:ix]:yield c,drop,route


class Fixture:
    def __init__(self,python):
        self.child=subprocess.Popen([python,'-B',str(HERE/'provider.py')],text=True,stdin=subprocess.PIPE,
                                    stdout=subprocess.PIPE)

    def call(self,op,value=None):
        self.child.stdin.write(json.dumps([op,value])+'\n')
        self.child.stdin.flush()
        if op=='end':return
        if not select.select([self.child.stdout],[],[],24)[0]:raise TimeoutError(op)
        raw=self.child.stdout.readline()
        if not raw:raise RuntimeError('provider closed')
        return json.loads(raw)

    def close(self):
        try:
            if self.child.poll() is None:
                self.call('end')
                if self.child.wait(timeout=15)!=0:raise RuntimeError('abnormal provider exit')
        finally:
            if self.child.poll() is None:self.child.terminate();self.child.wait()


def measure(observer,action):
    before=observer.calls
    cpu=time.process_time_ns()
    start=time.perf_counter_ns()
    value=action()
    return value,[time.perf_counter_ns()-start,time.process_time_ns()-cpu,observer.calls-before]


def one(reader,fixture,order,case,drop,route):
    from system import GLib,Incomplete,compare
    result={}
    r=fixture.call('start')
    result.update(r)
    retry=[]
    def setup():
        deadline=time.monotonic()+4.0
        while True:
            try:
                now=reader.read()
                v=now.observed
                if not (v['front'] and v['show'] and v['selected']==order and v['doc']=='left' and
                        v['focus']==['editor'] and v['field'] and v['count']==1 and v['enabled'] and v['press']):
                    result['last']=v
                    raise Incomplete('initial view')
                return now
            except (GLib.Error,Incomplete) as err:
                retry.append(str(err) if isinstance(err,Incomplete) else 'provider')
                if time.monotonic()>deadline:return None
                time.sleep(.035)
    first,result['discovery']=measure(reader,setup)
    result['retried']=len(retry)
    if not first or not r['shared']:
        result['failure']=retry[-1] if retry else 'window'
        return result
    result['first']=first.observed
    reader.flush()
    mod=fixture.call('edit',case)
    result['changed']=mod
    # Allow the two separate message loops to process the scripted edit.
    time.sleep(.055)
    try:
        now,result['read']=measure(reader,reader.read)
        result['current']=now.observed
        events=reader.flush()
        reason,stats=compare(first,now,events)
        result.update(events=stats,poll=reason)
    except (GLib.Error,Incomplete) as e:
        reason='unknown'
        result['error']=str(e) if isinstance(e,Incomplete) else 'provider'
        result['events']={'total':len(reader.flush())}
    if route=='page':
        decision=fixture.call('page')
    else:
        if reason is None and route=='signals' and not drop and (stats['lost_tab'] or stats['lost_field']):
            reason='observed loss'
        if reason is None and route=='lease' and r['epoch']!=mod['epoch']:reason='epoch changed'
        action=reason is None
        accepted=False
        if action:
            try:accepted,result['press']=measure(reader,lambda:reader.activate(now))
            except GLib.Error:reason='unknown response'
        decision=dict(attempt=action,reason=reason,reply=accepted)
    result['decision']=decision
    result['outcome']=fixture.call('judge',decision['attempt'])
    try:
        f=reader.read()
        result['after_selection']=f.observed['selected']
    except (GLib.Error,Incomplete):
        result['after_selection']=None
    result['client_kib']=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return result


def block(python,path,mode,pos,pilot):
    require_private()
    from system import Observer
    reader=Observer()
    f=Fixture(python)
    try:
        version=f.call('open',[mode,pos])
        with path.with_suffix('.a.jsonl').open('x') as first,path.with_suffix('.b.jsonl').open('x') as second:
            for c,drop,route in schedule(mode,pos):
                if pilot and not (c in ('steady','return','focus_return','other_focus','switch') and route=='signals' and not drop):continue
                row=one(reader,f,pos,c,drop,route)
                row.update(version,mode=mode,order=pos,case=c,drop=drop,route=route)
                print(json.dumps(row,sort_keys=True,separators=(',',':')),file=(second if drop else first),flush=True)
                if pilot:print(c,row.get('failure'),row.get('first',row.get('last')),row.get('poll'),row.get('events'),row.get('decision'),row.get('outcome',{}).get('receipts'),flush=True)
                if pilot and row.get('failure'):break
        f.call('close')
    finally:f.close()


if __name__=='__main__':
    if sys.argv[1]=='--isolated':
        block(sys.argv[2],Path(sys.argv[3]),sys.argv[4],int(sys.argv[5]),sys.argv[6]=='pilot')
    else:
        d=Path(sys.argv[1]).resolve()
        mode=sys.argv[2]
        pos=int(sys.argv[3])
        pilot=sys.argv[4:]==['--pilot']
        if mode not in SETTINGS or pos not in (0,1):raise ValueError('mode or order')
        dest=d/(mode+str(pos)+'.jsonl')
        if any(dest.with_suffix(ext).exists() for ext in ('.a.jsonl','.b.jsonl')) or not d.is_dir() or HERE.parents[1] not in d.parents:raise ValueError('new lab output required')
        isolated(['/usr/bin/python3','-B',__file__,'--isolated',sys.executable,str(dest),mode,str(pos),
                  'pilot' if pilot else 'study'],seconds=1500)
