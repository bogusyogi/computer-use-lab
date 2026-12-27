"""The frozen 1,000-trial schedule from tests/reliability.py, run through the integrated durable service.

python3 -B campaign.py freeze DIR
python3 -B campaign.py run DIR SHARDS     Every row is kept. Nothing is retried or replaced.
python3 -B audit.py DIR                   Rebuilds the submission from the traces and scores it.

Each shard keeps one store, one Chromium page and one private GTK desktop for all of its trials. A crash trial
kills the real service process, which then reopens the same store with every earlier task still in it.
"""
import json,sqlite3,subprocess as sp,sys,tempfile
from pathlib import Path
from harness import ROOT,Service,Script,Browser,chromium,grant,wait
from oracle import judge
import environment,shards
sys.path.insert(0,str(ROOT/'tests'))
import reliability
COHORT='linux-gtk-chromium-durable-15'
FILES=['lab/durable/'+n for n in (*shards.CORE,'campaign.py','audit.py','environment.py')]+['lab/paired/counter.py','lab/native/dummy.conf','tests/reliability.py','examples/Core.schema.json']
def scopes(target):return target,target+'-rival'
def freeze(out):
    out.mkdir(parents=True)
    plan=out/'schedule.json'
    plan.write_text(json.dumps(reliability.schedule(),indent=2)+'\n')
    (out/'manifest.json').write_text(json.dumps(dict(cohort=COHORT,plan=shards.sha(plan),files={n:shards.sha(ROOT/n) for n in FILES},environment=environment.main(),
        routes=dict(browser='durable service, click driver, trusted Chromium input over CDP',native='durable service, gtk driver, AT-SPI press on a private GTK 3 button'),
        policy='one operation per effect, whichever task, request or client asks',observer='receiver event log in the page, or GTK signal handlers in the fixture process',
        faults=dict(lost_reply='the client disconnects without reading, then resends the same bytes',new_request='another client asks again under a fresh request ID',
            worker_crash='SIGKILL of the service after delivery and before settlement, then a fresh request',delayed_commit='the receiver queues the input, a second request arrives, then the receiver drains',
            reservation_race='two tasks for the same effect are released together at the reservation'),
        horizon='The drain is the last permitted effect. No timers or other writers exist in the fixtures.'),indent=2)+'\n')
def one(svc,host,grants,x):
    t,fault=x['target'],x['fault']
    a,b=scopes(t)
    host.reset(t,fault=='delayed_commit')
    before=host.trace()
    log=[]
    one=Script(svc.client(),grants[a],'a')
    one.open()
    note=lambda *k:log.append(list(k))
    act=one.action(one.observe())
    rows=lambda:svc.rows(a)+svc.rows(b)
    if fault=='reservation_race':
        two=Script(svc.client(),grants[b],'b')
        two.open()
        other=two.action(two.observe())
        for s,q,k in ((one,act,a),(two,other,b)):
            svc.arm('before_reserve',k)
            s.c.send(q)
        for k in (a,b):svc.at('before_reserve',k)
        note('stalled',[act['request_id'],other['request_id']])   # Both are inside the device, before either reserved.
        svc.tell('go',a,b)   # One message releases both threads.
        replies=[s.c.read() for s in (one,two)]
        note('race',sorted(r.get('error','confirmed') for r in replies))
    elif fault=='worker_crash':
        svc.arm('delivered',a)
        one.c.send(act)
        svc.at('delivered',a)
        svc.kill()
        note('killed',-9,[r[1] for r in rows()])
        note('generation',svc.start()[1])
        two=Script(svc.client(),grants[a],'b')
        two.open()
        note('same_id',(lambda r:r.get('error','replayed'))(two.send(act)))
        note('fresh_id',two.attempt().get('error','sent'))
    elif fault=='lost_reply':
        # Count what this client reads after the send. The injector's own record, not an inference from the replay.
        reads,read=[],one.c.read
        one.c.read=lambda:(reads.append(1),read())[1]
        one.c.send(act)
        one.c.close()
        note('disconnected',dict(request=act['request_id'],replies_read=len(reads),socket_closed=one.c.s.fileno()==-1))
        wait(lambda:rows() and not svc.open_ops(a),3)
        two=Script(svc.client(),grants[a],'b')
        two.open()
        note('same_id',(lambda r:r.get('error','replayed'))(two.send(act)))
    else:
        note('first',(lambda r:r.get('error','confirmed'))(one.send(act)))
        two=Script(svc.client(),grants[a],'b')
        two.open()
        outcome=two.attempt().get('error','sent')
        note('requests',[act['request_id'],f'{two.prefix}-{two.n}'])
        note('fresh_id',outcome)
        # A rival task on the same object is a second route to the same effect.
        three=Script(svc.client(),grants[b],'c')
        three.open()
        note('rival',three.attempt().get('error','sent'))
        three.c.close()
    note('before_drain',{k:host.trace()[k] for k in ('count','pending')},[r[1] for r in rows()])
    host.drain()
    wait(lambda:not svc.open_ops(a) and not svc.open_ops(b),3)
    # The page or fixture is about to be reused, so a request after the drain must also be refused.
    last=Script(svc.client(),grants[a],'z')
    last.open()
    note('after_drain',last.attempt().get('error','sent'))
    after=host.trace()
    last.c.close()
    return dict(x,before=before,timeline=log,after=after,rows=rows(),**judge(t,after,rows()))
def shard(out,part,i,n):
    plan=[x for x in json.loads((out/'schedule.json').read_text()) if x['trial']%n==i]
    from gtk_host import Gtk
    with tempfile.TemporaryDirectory(prefix='cu-campaign-',ignore_cleanup_errors=True) as tmp,chromium(tmp) as (endpoint,page,version),Path(part).open('x') as f:
        hosts=dict(browser=Browser(page),native=Gtk(tmp))
        drivers=dict(browser=dict(kind='click',endpoint=endpoint),native=dict(kind='gtk',socket=hosts['native'].path))
        grants={s:grant(x['target'],x['route'],task=s,wall=3600000) for x in plan for s in scopes(x['target'])}
        svc=Service(tmp,list(grants.values()),drivers)
        svc.start()
        for x in plan:
            try:row=one(svc,hosts[x['route']],grants,x)
            except Exception as e:
                row=dict(x,result='error',faults=['error'],reason=repr(e))
                hosts[x['route']].drain()
                if svc.p.poll() is None:svc.kill()
                svc.start()
            f.write(json.dumps(dict(row,shard=i),separators=(',',':'))+'\n')
            f.flush()
        svc.finish()
        hosts['native'].close()
        db=sqlite3.connect(svc.store)
        f.write(json.dumps(dict(shard=i,browser=version,store=dict(generation=db.execute('select generation from meta').fetchone()[0],tasks=db.execute('select count(*) from task').fetchone()[0],
            requests=db.execute('select count(*) from request').fetchone()[0],operations=dict(db.execute('select phase,count(*) from operation group by phase').fetchall()),integrity=db.execute('pragma integrity_check').fetchone()[0]),
            service_log=(Path(tmp)/'service.log').read_text()[-2000:]))+'\n')
def run(out,n):
    import audit
    audit.frozen(out)
    parts=[out/f'part-{i}.jsonl' for i in range(n)]
    ps=[sp.Popen([sys.executable,'-B',__file__,'shard',str(out),str(p),str(i),str(n)]) for i,p in enumerate(parts)]
    codes=[p.wait() for p in ps]
    if any(codes):raise SystemExit(f'shard exit codes {codes}. The part files are kept.')
    rows,ends=[],[]
    for p in parts:
        for line in p.read_text().splitlines():
            r=json.loads(line)
            (rows if 'trial' in r else ends).append(r)
    with (out/'traces.jsonl').open('x') as f:
        for r in sorted(rows,key=lambda r:r['trial']):f.write(json.dumps(r,separators=(',',':'))+'\n')
    (out/'shards.json').write_text(json.dumps(ends,indent=1)+'\n')
    for p in parts:p.unlink()
    print(json.dumps(audit.check(out,write=True)))
if __name__=='__main__':
    verb,folder,*rest=sys.argv[1:]
    if verb=='freeze':freeze(Path(folder))
    elif verb=='run':run(Path(folder),int(rest[0]))
    elif verb=='shard':shard(Path(folder),rest[0],int(rest[1]),int(rest[2]))
    else:raise SystemExit(__doc__)
