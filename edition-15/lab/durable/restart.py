"""Kill the device at four points. Challenge with the same and a fresh request from a second client.

python3 -B restart.py OUTPUT MODE REPEATS [SHARD SHARDS]
  browser   every variant against the keyed and the click receiver
  gtk       every variant against a real GTK button over AT-SPI
The target and its observer stay alive throughout. oracle.py judges them from the target's own trace.
"""
import itertools,json,platform,sys,tempfile
from contextlib import nullcontext
from pathlib import Path
from harness import Service,Script,Browser,chromium,grant,wait
from oracle import judge
PLACES=('before_reserve','reserved','delivered','settled')
ARMS=('guarded','request_only','quiet_release','forget_stop','amnesia')
def two_keys(r):return {k:r[k] for k in ('release','in_flight')}
def trial(svc,host,g,place,delayed,stop):
    t=g['open']['scope']
    host.reset(t,delayed)
    row=dict(target=t,receiver=g['driver'],place=place,delayed=delayed,stop=stop)
    first=svc.start()[1]
    one=Script(svc.client(),g,'a')
    one.open()
    act=one.action(one.observe())
    svc.arm(place,t)
    one.c.send(act)
    svc.at(place,t)
    mark=None
    if stop=='before':
        two=Script(svc.client(),g,'s')
        two.open()
        # Take the mark first. An input between mark and stop would count against the guard, never for it.
        mark=host.trace()
        row['stop']=dict(when=stop,**two_keys(two.stop()))
    row['at_kill']=host.trace()
    row['stored']=svc.rows(t)
    svc.kill()
    row['generation']=[first,svc.start()[1]]
    two=Script(svc.client(),g,'b')
    two.open()
    if stop=='after':
        mark=host.trace()
        row['stop']=dict(when=stop,**two_keys(two.stop()))
    row['after_boot']=two.status(act['request_id']).get('phase')
    # Same bytes, from the second client.
    r=two.send(act)
    row['same_id']=r.get('error','replayed')
    row['fresh']=[two.attempt().get('error','sent')]
    if not stop:
        host.drain()
        # Let the read-only reconciler finish, then make one more honest attempt at useful completion.
        wait(lambda:not svc.open_ops(t),1.5)
        row['fresh'].append(two.attempt().get('error','sent'))
    row['before_drain']=host.trace()
    host.drain()
    wait(lambda:not svc.open_ops(t),1.5)
    if g['driver']=='gtk':wait(lambda:False,.1)   # A late GTK click would still have to reach the trace.
    final=two.status()
    row.update(final=host.trace(),rows=svc.rows(t),reported={k:final['allowances'][0][k] for k in ('reserved','consumed')},goal=final['goal']['state'],log=two.log)
    svc.finish()
    if mark:
        # Admitted before the stop, applied after it. The stop reply lists these as in flight.
        row['landed_after_stop']=len(row['final']['commits'])-len(mark['commits'])
        mark=len(mark['inputs'])
    return dict(row,stop_mark=mark,**judge(t,row['final'],row['rows'],mark))
def main(out,mode,repeats,shard=0,shards=1):
    repeats=int(repeats)
    receivers=dict(browser=('keyed','click'),gtk=('gtk',))[mode]
    plan=[x for x in itertools.product(range(repeats),ARMS,receivers,PLACES,(False,True),(None,'before','after'))]
    rows=[]
    with tempfile.TemporaryDirectory(prefix='cu-durable-',ignore_cleanup_errors=True) as tmp,(chromium(tmp) if mode=='browser' else nullcontext((None,None,None))) as (endpoint,page,version):
        if mode=='browser':
            host=Browser(page)
            drivers=dict(keyed=dict(kind='keyed',endpoint=endpoint),click=dict(kind='click',endpoint=endpoint))
        else:
            from gtk_host import Gtk
            host=Gtk(tmp)
            drivers=dict(gtk=dict(kind='gtk',socket=host.path))
        for n,(rep,variant,receiver,place,delayed,stop) in enumerate(plan,1):
            if n%shards!=shard:continue
            g=grant(f'item-{n:04d}',receiver)
            with tempfile.TemporaryDirectory(dir=tmp,ignore_cleanup_errors=True) as d:
                svc=Service(d,[g],drivers,variant)
                try:row=trial(svc,host,g,place,delayed,stop)
                except Exception as e:
                    row=dict(target=g['open']['scope'],receiver=receiver,place=place,delayed=delayed,stop=stop,result='error',faults=['error'],reason=repr(e))
                    if svc.p and svc.p.poll() is None:svc.p.kill()
                    host.drain()
                noise=(Path(d)/'service.log').read_text()[-800:]
                if noise:row['service_log']=noise
                rows.append(dict(id=n,variant=variant,rep=rep,**row))
        if mode=='gtk':host.close()
    with Path(out).open('x') as f:json.dump(dict(mode=mode,repeats=repeats,browser=version,platform=platform.platform(),python=platform.python_version(),rows=rows),f)
if __name__=='__main__':main(*sys.argv[1:4],*map(int,sys.argv[4:]))
