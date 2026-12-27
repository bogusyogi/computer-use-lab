"""Host side of the lab. Owns the target, the injector and an observer the service cannot see."""
import json,os,secrets,select,signal,sqlite3,subprocess as sp,sys,tempfile,time
from contextlib import contextmanager
from pathlib import Path
from device import token_hash
from link import Client
HERE=Path(__file__).resolve().parent
TOKENS=dict(alice='alice-'+secrets.token_hex(8),mallory='mallory-'+secrets.token_hex(8))
def grant(target,driver,verb='increment',exclusive=True,checks=(),budget=5,wall=120000,**extra):
    effect=dict(kind='selected' if verb=='select' else 'count',object=target,value='Right' if verb=='select' else 1)
    if verb=='select':effect['group']='Legend position'
    binding=dict(account='work',object=target,revision='doc19',verb=verb,destination=dict(kind='none'),payload=dict(kind='sealed',id='one',revision='value1'))
    return dict(principal='alice',driver=driver,surface='lab:'+target,policy_rev='durable-1',exclusive=exclusive,**extra,
        open=dict(v=3,method='open',versions=[3],operating_profile='strict',mode='direct',placement='current',scope=target,
            perception=dict(profile='strict',ceiling='off',remote_images=False),planner=dict(mode='none',priority='reliability'),disclosure=[],
            interaction='foreground_allowed',requirements=[dict(key='W1',limit=1,binding=binding,**effect),*checks],
            budget=dict(dispatches=budget,wall_ms=wall,max_prompts=0)))
class Service:
    """Starts, kills and restarts the device process against one persistent store."""
    def __init__(self,folder,tasks,drivers,variant='guarded'):
        self.dir=Path(folder)
        self.grants=self.dir/'grants.json'
        self.grants.write_text(json.dumps(dict(principals={k:token_hash(v) for k,v in TOKENS.items()},tasks=tasks)))
        self.store=self.dir/'store.sqlite'
        self.path=self.dir/'d.sock'
        self.conf=self.dir/'conf.json'
        self.conf.write_text(json.dumps(dict(store=str(self.store),socket=str(self.path),grants=str(self.grants),drivers=drivers,variant=variant)))
        self.p=None
    def start(self):
        self.p=sp.Popen([sys.executable,'-B',str(HERE/'runner.py'),str(self.conf)],stdin=sp.PIPE,stdout=sp.PIPE,text=True,bufsize=1)
        return self.line()
    def line(self):
        if not select.select([self.p.stdout],[],[],12)[0]:raise TimeoutError('service output')
        s=self.p.stdout.readline()
        if not s:raise RuntimeError('service exited '+str(self.p.wait()))
        return json.loads(s)
    def tell(self,*cmd):
        self.p.stdin.write(json.dumps(cmd)+'\n')
        assert self.line()==['ok']
    def arm(self,place,task):self.tell('arm',place,task)
    def kill(self):
        self.p.send_signal(signal.SIGKILL)
        code=self.p.wait(10)
        self.p.stdin.close()
        self.p.stdout.close()
        assert code==-9
        return code
    def finish(self):
        if self.p and self.p.poll() is None:
            self.p.stdin.close()
            assert self.p.wait(20)==0
            self.p.stdout.close()
    def client(self,who='alice',timeout=30):return Client(self.path,TOKENS[who],timeout)
    def rows(self,task):
        db=sqlite3.connect(f'file:{self.store}?mode=ro',uri=True)
        try:return [list(r) for r in db.execute('select id,phase,basis,request from operation where task=? order by rowid',(task,))]
        finally:db.close()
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
        if 'error' not in r:self.session=r['session']
        return r
    def base(self,m):return dict(v=3,method=m,request_id=self.id(),session=self.session,task=self.g['open']['scope'])
    def observe(self):return self.send(dict(self.base('observe'),surface=self.g['surface'],scope=self.g['open']['scope']))
    def action(self,view):
        w=self.g['open']['requirements'][0]
        node=view['nodes'][0]
        return dict(self.base('act'),**{k:view[k] for k in ('intent_rev','policy_rev','view_epoch','lease_epoch','snapshot','surface')},requirement='W1',allowance_id='allow-W1',
            op=dict(kind=(node['actions'] or ['invoke'])[0],ref=node['ref']),expect={k:w[k] for k in ('kind','object','group','value') if k in w},deadline_ms=2500)
    def attempt(self):
        v=self.observe()
        return v if 'error' in v else self.send(self.action(v))
    def status(self,original=None):return self.send(dict(self.base('status'),**(dict(original_request_id=original) if original else {})))
    def stop(self):return self.send(self.base('stop'))
@contextmanager
def chromium(folder):
    """A disposable headless browser that outlives every service process."""
    from playwright.sync_api import sync_playwright
    exe=os.environ.get('CU_CHROMIUM','/usr/bin/chromium')
    prof=Path(folder)/'profile'
    p=sp.Popen([exe,'--headless=new','--remote-debugging-port=0','--remote-debugging-address=127.0.0.1','--no-first-run','--disable-background-networking',
                '--disable-gpu',f'--user-data-dir={prof}',(HERE/'receiver.html').as_uri()],stdout=sp.DEVNULL,stderr=sp.DEVNULL)
    try:
        port=prof/'DevToolsActivePort'
        for _ in range(200):
            if port.exists() and port.read_text().strip():break
            time.sleep(.05)
        endpoint='http://127.0.0.1:'+port.read_text().split()[0]
        with sync_playwright() as pw:
            b=pw.chromium.connect_over_cdp(endpoint)
            page=b.contexts[0].pages[0]
            page.wait_for_function('()=>typeof look==="function"')
            yield endpoint,page,b.version
    finally:
        p.terminate()
        p.wait(10)
