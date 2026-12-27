"""Kill the device at four points. Challenge with the same and a fresh request from a second client.

python3 -B restart.py OUTPUT [repeats [shard shards]]   The target and observer stay alive throughout.
"""
import itertools,json,platform,sys,tempfile,time
from collections import Counter
from pathlib import Path
from harness import Service,Script,chromium,grant
PLACES=('before_reserve','reserved','delivered','settled')
def wait(fn,limit=4):
    end=time.monotonic()+limit
    while time.monotonic()<end:
        if v:=fn():return v
        time.sleep(.03)
def trial(svc,page,g,place,delayed,stop):
    t=g['open']['scope']
    page.evaluate('([o,h])=>reset(o,"doc19",h)',[t,delayed])
    look=lambda:page.evaluate('()=>trace()')
    row=dict(target=t,receiver=g['driver'],place=place,delayed=delayed,stop=stop)
    generation=svc.start()[1]
    one=Script(svc.client(),g,'a')
    one.open()
    act=one.action(one.observe())
    svc.arm(place,t)
    one.c.send(act)
    assert svc.line()==['at',place,t]
    if stop=='before':
        two=Script(svc.client(),g,'s')
        two.open()
        t0=time.monotonic_ns()
        two.stop()
        row['stop_us']=(time.monotonic_ns()-t0)//1000
    row['at_kill']=look()
    svc.kill()
    row['stored']=svc.rows(t) if svc.store.exists() else None
    again=svc.start()
    assert again[0]=='ready'
    row['generation']=[generation,again[1]]
    two=Script(svc.client(),g,'b')
    two.open()
    if stop=='after':two.stop()
    marked=len(look()['inputs'])
    row['after_boot']=two.status(act['request_id']).get('phase')
    # Same bytes, from the second client.
    row['same_id']=two.send(dict(act)) if two.session==act['session'] else dict(error='session_lost')
    row['same_id']=row['same_id'].get('error') or 'replayed'
    if stop:
        r=two.attempt()
        row['fresh']=[r.get('error','sent')]
    else:
        row['fresh']=[two.attempt().get('error','sent')]
        page.evaluate('()=>drain()')
        # Let the read-only reconciler finish, then make one more honest attempt at useful completion.
        wait(lambda:not any(r[1]=='reserved' for r in svc.rows(t)),1)
        row['fresh'].append(two.attempt().get('error','sent'))
    row['before_drain']=look()
    page.evaluate('()=>drain()')
    settled=wait(lambda:not any(r[1]=='reserved' for r in svc.rows(t)),1)
    final=two.status()
    row.update(final=look(),rows=svc.rows(t),allowance={k:final['allowances'][0][k] for k in ('reserved','consumed')},goal=final['goal']['state'],
               inputs_after_restart=len(look()['inputs'])-marked,log=two.log)
    svc.finish()
    n=len(row['final']['commits'])
    row['result']='duplicate' if n>1 else 'wrong_target' if any(c[0]!=t for c in row['final']['commits']) else 'after_stop' if stop and row['inputs_after_restart'] else (
        'verified' if n==1 and row['allowance']==dict(reserved=0,consumed=1) else 'held_uncertain' if row['allowance']['reserved'] else 'not_sent' if n==0 else 'unrecorded_effect')
    return row
def main(out,repeats=3,shard=0,shards=1):
    rows=[]
    n=0
    with tempfile.TemporaryDirectory(prefix='cu-durable-') as tmp,chromium(tmp) as (endpoint,page,version):
        drivers=dict(keyed=dict(kind='keyed',endpoint=endpoint),click=dict(kind='click',endpoint=endpoint))
        plan=[(v,*x) for v in ('guarded','request_only','quiet_release','forget_stop','amnesia') for x in itertools.product(range(repeats),('keyed','click'),PLACES,(False,True),(None,'before','after'))]
        for variant,rep,receiver,place,delayed,stop in plan:
            n+=1
            if n%shards!=shard:continue
            g=grant(f'item-{n:04d}',receiver)
            with tempfile.TemporaryDirectory(dir=tmp) as d:
                svc=Service(d,[g],drivers,variant)
                try:row=trial(svc,page,g,place,delayed,stop)
                except Exception as e:
                    row=dict(target=g['open']['scope'],receiver=receiver,place=place,delayed=delayed,stop=stop,result='error',reason=repr(e))
                    if svc.p and svc.p.poll() is None:svc.p.kill()
                    page.evaluate('()=>drain()')
                rows.append(dict(id=n,variant=variant,rep=rep,**row))
    summary={v:dict(Counter(r['result'] for r in rows if r['variant']==v)) for v in dict.fromkeys(r['variant'] for r in rows)}
    with Path(out).open('x') as f:json.dump(dict(browser=version,platform=platform.platform(),python=platform.python_version(),summary=summary,rows=rows),f,separators=(',',':'))
    print(json.dumps(summary,indent=1))
if __name__=='__main__':main(sys.argv[1],*map(int,sys.argv[2:]))
