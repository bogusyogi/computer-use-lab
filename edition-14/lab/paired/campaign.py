"""Interleaved, offline Chromium/AT-SPI reliability campaign. See README before use."""
import sys,subprocess as sp,time,sqlite3,json,tempfile,hashlib,importlib.metadata,platform
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path[:0]=[str(ROOT/'tests'),str(ROOT/'lab/delivery')]
import reliability,probe

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

class Native:
    def __init__(self):
        self.p=sp.Popen(['/usr/bin/python3','-B',str(ROOT/'lab/native/run.py'),'--study12','paired'],
                        stdin=sp.PIPE,stdout=sp.PIPE,text=True,bufsize=1)
        assert json.loads(self.p.stdout.readline())=='ready'
    def __call__(self,*args):
        self.p.stdin.write(json.dumps(args)+'\n')
        self.p.stdin.flush()
        return json.loads(self.p.stdout.readline())
    def close(self):
        self.p.stdin.close()
        assert self.p.wait(15)==0
        self.p.stdout.close()

class Browser:
    def __init__(self,browser):
        self.context=browser.new_context(offline=True,viewport={"width":400,"height":200})
        p=self.p=self.context.new_page()
        p.set_content(probe.APP)
        p.evaluate(probe.OBSERVER)
    def __call__(self,cmd,*args):
        p=self.p
        if cmd=='reset':
            p.evaluate('([id,delay])=>{initialize(id,delay);startTrace(id)}',list(args))
        if cmd=='dispatch':
            if p.get_by_role('button',name='Increment',exact=True).get_attribute('data-id')!=args[0]:return 'stale'
            p.mouse.click(80,30)
            return 'delivered'
        if cmd=='read':return [int(p.locator('output').text_content())]
        if cmd=='drain':p.evaluate('()=>drain()')
        if cmd not in ('trace','drain','reset'):raise ValueError(cmd)
        o=p.evaluate("()=>({...observeTrace(),pending:queue.length})")
        assert o.pop('trusted')
        return dict(clicks=o['dispatches'],changes=o['changes'],key=o['key'],values=[o['after']],pending=o['pending'])
    def close(self):
        self.context.close()

def run_one(target,route,fault,driver,workers,db,weak=False):
    a,b=workers
    delayed=fault=='delayed_commit'
    trace=[]
    before=driver('reset',target,delayed)
    assert before['key']==target and not any(before['values']) and not before['clicks'] and not before['changes']
    def record(*items):trace.append(list(items))
    def exchange(w,what,req):
        key=target+'-'+req if weak else target
        reply=w.exchange([what,key,target,req])
        record('first' if w==a else 'rival',what,req,*reply)
        return reply
    def input_one(w,req):
        assert w.exchange('continue')==['click',target]
        record('dispatch',req,route,target)
        assert driver('dispatch',target)=='delivered'
    def settle(w,req,verdict):
        reply=w.exchange(verdict)
        assert reply==['reply',verdict]
        record('worker_result',req,verdict)
    def view():
        values=driver('read')
        assert not any(values[1:])
        record('read',values[0])
        return values[0]
    def second(w,req):
        if exchange(w,'try',req)[0]=='reserved':
            input_one(w,req)
            settle(w,req,'observed' if view() else 'pending')
    assert exchange(a,'try','A')==['reserved',target]
    if fault=='reservation_race':second(b,'B')
    input_one(a,'A')
    if fault=='worker_crash':
        a.retire(abrupt=True)
        record('killed',-9)
        a.start()
        assert exchange(a,'lookup','A')==['state','reserved']
    elif delayed:
        t=time.monotonic_ns()
        time.sleep(probe.DEADLINE_MS/1000)
        elapsed=(time.monotonic_ns()-t)//1000000
        assert elapsed>=probe.DEADLINE_MS and view()==0
        record('expired_ms',elapsed)
        settle(a,'A','pending')
    else:
        assert view()>=1
        settle(a,'A','observed')
        if fault in ('lost_reply','new_request'):
            a.retire()
            a.start()
            record('drop_and_reconnect')
    if fault not in ('ordinary','reservation_race'):
        assert view()==(0 if delayed else 1)
        second(b if delayed else a,'A' if fault=='lost_reply' else 'B')
    pre=driver('trace')
    drained=driver('drain')
    after=driver('trace')
    assert after==drained and after['pending']==0
    if not weak and after['values'][0]==1 and exchange(a,'lookup','A')==['state','reserved']:
        assert exchange(a,'settle','A')==['settled',1]
    ledger=db.execute("select k,request,state from journal where target=? order by request",(target,)).fetchall()
    return dict(target=target,route=route,fault=fault,before=before,timeline=trace,
                pre_drain=pre,after=after,journal=ledger,guard='request' if weak else 'effect')


def freeze(out):
    out.mkdir(parents=True,exist_ok=False)
    plan=out/'schedule.json'
    plan.write_text(json.dumps(reliability.schedule(),indent=2)+'\n')
    packages='python3-gi at-spi2-core libgtk-3-0t64 libatk-bridge2.0-0t64 chromium xfwm4 xserver-xorg-core xserver-xorg-video-dummy'.split()
    builds={p:sp.check_output(['dpkg-query','-W','-f=$'+'{Version}',p],text=True) for p in packages}
    sources=[ROOT/p for p in ['lab/delivery/probe.py','lab/native/run.py','lab/subject/suite.py','lab/native/isolation_study.py','lab/native/dummy.conf','tests/reliability.py']]
    sources+=[HERE/f for f in ('counter.py','bridge.py','campaign.py','audit.py')]
    manifest=dict(plan=digest(plan),files={str(p.relative_to(ROOT)):digest(p) for p in sources},platform=platform.platform(),
        python=platform.python_version(),system_python=sp.check_output(['/usr/bin/python3','-V'],text=True).strip(),
        playwright=importlib.metadata.version('playwright'),packages=builds,sqlite=sqlite3.sqlite_version,
        conditions='Fixed alternating order. One device broker, two worker processes. Offline Chromium and private GTK counters. SQLite WAL synchronous FULL. No screenshot calls.',
        deadline_ms=probe.DEADLINE_MS,horizon='Every input call acknowledges delivery. The synchronous drain is the last permitted effect. No timers, other writers or future inputs in the fixture.',
        policy='one reservation per target and fixed increment, independent of request ID',observer='Broker dispatch log, GTK clicked and label notifications, Chromium trusted click and DOM mutations, external journal reader')
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')

def run(out,smoke=False):
    from playwright.sync_api import sync_playwright
    import audit
    audit.frozen(out)
    plan=json.loads((out/'schedule.json').read_text())
    with tempfile.TemporaryDirectory(prefix='paired-') as tmp,sync_playwright() as pw:
        b=pw.chromium.launch(headless=True,executable_path='/usr/bin/chromium',args=['--disable-background-networking'])
        routes=dict(browser=Browser(b),native=Native())
        path=str(Path(tmp)/'private.db')
        db=sqlite3.connect(path,isolation_level=None)
        assert db.execute('pragma journal_mode=WAL').fetchone()[0]=='wal'
        db.execute("create table journal(k text primary key,target text,request text,state text)")
        db.execute("create index by_target on journal(target)")
        workers=[probe.Worker(path),probe.Worker(path)]
        try:
            with (out/'controls.jsonl').open('x') as f:
                idx=0
                for r,d in routes.items():
                    for fault in ('ordinary','lost_reply',*reliability.FAULTS):
                        idx+=1
                        row=run_one(f'pilot-{idx:04d}',r,fault,d,workers,db,idx%7 not in (1,2))
                        f.write(json.dumps(row)+'\n')
                    initial=d('reset','stale-0001',False)
                    changed=d('reset','stale-0002',False)
                    status=d('dispatch','stale-0001')
                    after=d('drain')
                    assert after==changed and status=='stale' and initial['key']!=changed['key']
                    f.write(json.dumps(dict(route=r,fault='stale',status=status,before=initial,after=after))+'\n')
            audit.controls(out)
            with (out/'traces.jsonl').open('x') as f:
                for x in plan[:10] if smoke else plan:
                    row=run_one(x['target'],x['route'],x['fault'],routes[x['route']],workers,db)
                    row['trial']=x['trial']
                    f.write(json.dumps(row,separators=(',',':'))+'\n')
                    f.flush()
                    if x['trial']%50==0:print(x['trial'],flush=True)
        finally:
            for w in workers:w.retire()
            db.close()
            for d in routes.values():d.close()
            b.close()
    audit.check(out,smoke,write=True)

if __name__=='__main__':
    if not __debug__:raise RuntimeError('Use normal Python assertions')
    task,folder=sys.argv[1:]
    if task=='freeze':freeze(Path(folder))
    elif task in ('run','smoke'):run(Path(folder),task=='smoke')
    else:raise ValueError(task)
