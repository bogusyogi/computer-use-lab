"""Host side of the lab. Owns the target, the injector and an observer the service cannot see."""
import json,os,secrets,signal,sqlite3,subprocess as sp,sys,tempfile,time
from contextlib import contextmanager
from pathlib import Path
from device import token_hash
from ledger import digest
from link import Client
from lines import Lines
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
TOKENS={k:k+'-'+secrets.token_hex(8) for k in ('alice','mallory')}
def grant(target,driver,verb='increment',exclusive=True,checks=(),budget=5,wall=120000,task=None,authorization=None,**extra):
    task=task or target
    effect=dict(kind='selected' if verb=='select' else 'count',object=target,value='Right' if verb=='select' else 1)
    if verb=='select':effect['group']='Legend position'
    binding=dict(account='work',object=target,revision='doc19',verb=verb,destination=dict(kind='none'),payload=dict(kind='sealed',id='one',revision='value1'))
    # Unless the host says otherwise, grants for one identical binding share one authorization, as competing routes do.
    return dict(authorizations=dict(W1=authorization or 'auth-'+digest(binding)[:24]),principal='alice',driver=driver,surface='lab:'+target,policy_rev='durable-1',exclusive=exclusive,**extra,
        open=dict(v=3,method='open',versions=[3],operating_profile='strict',mode='direct',placement='current',scope=task,
            perception=dict(profile='strict',ceiling='off',remote_images=False),planner=dict(mode='none',priority='reliability'),disclosure=[],
            interaction='foreground_allowed',requirements=[dict(key='W1',limit=1,binding=binding,**effect),*checks],
            budget=dict(dispatches=budget,wall_ms=wall,max_prompts=0)))
class Service:
    """Starts, kills and restarts the device process against one persistent store."""
    def __init__(self,folder,tasks,drivers,variant='guarded',env=None):
        self.env=env
        self.dir=Path(folder)
        self.grants=self.dir/'grants.json'
        self.grants.write_text(json.dumps(dict(principals={k:token_hash(v) for k,v in TOKENS.items()},tasks=tasks)))
        self.store=self.dir/'store.sqlite'
        self.path=self.dir/'d.sock'
        self.conf=self.dir/'conf.json'
        self.conf.write_text(json.dumps(dict(store=str(self.store),socket=str(self.path),grants=str(self.grants),drivers=drivers,variant=variant)))
        self.p=None
    def start(self,accept=('ready',)):
        """One process at a time per handle. Anything it says out of turn waits in said."""
        self.said=[]
        self.p=sp.Popen([sys.executable,'-B',str(HERE/'runner.py'),str(self.conf)],stdin=sp.PIPE,stdout=sp.PIPE,stderr=self.log(),text=True,bufsize=1,env=self.env and dict(os.environ,**self.env))
        self.lines=Lines(self.p)
        r=self.line()
        assert r[0] in accept,r
        return r
    def log(self):return open(self.dir/'service.log','a')
    def line(self,timeout=15):return self.lines.next(timeout)
    def at(self,place,task):
        """Wait until the service reports that it stalled at the armed point."""
        want=['at',place,task]
        while want not in self.said:self.said.append(self.line())
        self.said.remove(want)
    def tell(self,*cmd):
        self.p.stdin.write(json.dumps(cmd)+'\n')
        while (r:=self.line())!=['ok']:self.said.append(r)
    def arm(self,place,task):self.tell('arm',place,task)
    def go(self,*tasks):self.tell('go',*tasks)
    def kill(self):
        self.p.send_signal(signal.SIGKILL)
        code=self.p.wait(10)
        self.p.stdin.close()
        assert code==-9
        return code
    def finish(self):
        if self.p and self.p.poll() is None:
            self.p.stdin.close()
            code=self.p.wait(20)
            assert code==0,(code,(self.dir/'service.log').read_text()[-900:])
    def client(self,who='alice',timeout=30):return Client(self.path,TOKENS[who],timeout)
    def rows(self,task):
        if not self.store.exists():return []
        db=sqlite3.connect(f'file:{self.store}?mode=ro',uri=True)
        try:return [list(r) for r in db.execute("""select id,phase,basis,request,json_extract(receipt,'$.operation'),json_extract(receipt,'$.allowance.binding.object'),json_extract(binding,'$.object')
            from operation where task=? order by rowid""",(task,))]
        finally:db.close()
    def open_ops(self,task):return [r for r in self.rows(task) if r[1]=='reserved']
class Script:
    """A deterministic caller. Knows only the public protocol."""
    def __init__(self,client,grant,prefix):
        self.c,self.g,self.n,self.prefix=client,grant,0,prefix
        self.log=[]
    def id(self):
        self.n+=1
        return f'{self.prefix}-{self.n}'
    def send(self,q):
        r=self.c(q)
        self.log.append([q['method'],q['request_id'],r.get('error') or r.get('phase') or 'ok'])
        return r
    def open(self):
        r=self.send(dict(self.g['open'],request_id=self.id()))
        if 'error' not in r:self.session,self.verb=r['session'],r['capabilities'][-1]
        return r
    def base(self,m):return dict(v=3,method=m,request_id=self.id(),session=self.session,task=self.g['open']['scope'])
    def observe(self):return self.send(dict(self.base('observe'),surface=self.g['surface'],scope=self.g['open']['scope']))
    def action(self,view):
        """Built even when the view offers no action. The device has to refuse it."""
        w=self.g['open']['requirements'][0]
        node=view['nodes'][0]
        return dict(self.base('act'),**{k:view[k] for k in ('intent_rev','policy_rev','view_epoch','lease_epoch','snapshot','surface')},requirement='W1',allowance_id='allow-W1',
            op=dict(kind=self.verb,ref=node['ref']),expect={k:w[k] for k in ('kind','object','group','value') if k in w},deadline_ms=2500)
    def attempt(self):
        v=self.observe()
        return v if 'error' in v else self.send(self.action(v))
    def status(self,original=None):return self.send(dict(self.base('status'),**(dict(original_request_id=original) if original else {})))
    def stop(self):return self.send(self.base('stop'))
@contextmanager
def chromium(folder):
    """A disposable headless browser in its own process group. It outlives every service process."""
    from playwright.sync_api import sync_playwright
    exe=os.environ.get('CU_CHROMIUM','/usr/bin/chromium')
    prof=Path(folder)/'profile'
    p=sp.Popen([exe,'--headless=new','--remote-debugging-port=0','--remote-debugging-address=127.0.0.1','--no-first-run','--disable-background-networking',
                '--disable-gpu',f'--user-data-dir={prof}',(HERE/'receiver.html').as_uri()],stdout=sp.DEVNULL,stderr=sp.DEVNULL,start_new_session=True)
    try:
        port=prof/'DevToolsActivePort'
        for _ in range(400):
            if port.exists() and port.read_text().strip():break
            time.sleep(.05)
        endpoint='http://127.0.0.1:'+port.read_text().split()[0]
        with sync_playwright() as pw:
            b=pw.chromium.connect_over_cdp(endpoint)
            page=b.contexts[0].pages[0]
            page.wait_for_function('()=>typeof look==="function"')
            page.browser_pid=p.pid
            yield endpoint,page,b.version
    finally:
        os.killpg(p.pid,signal.SIGCONT)
        p.terminate()
        p.wait(10)
class Browser:
    """Host handle on the page. The device has its own separate connection."""
    def __init__(self,page):self.page=page
    def reset(self,object,hold,revision='doc19'):self.page.evaluate('([o,r,h])=>reset(o,r,h)',[object,revision,hold])
    def trace(self):return self.page.evaluate('()=>trace()')
    def drain(self):self.page.evaluate('()=>drain()')
    def freeze(self):os.killpg(self.page.browser_pid,signal.SIGSTOP)
    def thaw(self):os.killpg(self.page.browser_pid,signal.SIGCONT)
def wait(fn,limit=4):
    end=time.monotonic()+limit
    while time.monotonic()<end:
        if v:=fn():return v
        time.sleep(.02)
