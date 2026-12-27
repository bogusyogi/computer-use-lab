from ledger import digest
from contextlib import contextmanager
import os, subprocess as sp,time,signal
from pathlib import Path
HERE=Path('lab/durable').resolve()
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
                '--disable-gpu',f'--user-data-dir={prof}','about:blank'],stdout=sp.DEVNULL,stderr=sp.DEVNULL,start_new_session=True)
    try:
        port=prof/'DevToolsActivePort'
        for _ in range(400):
            if port.exists() and port.read_text().strip():break
            time.sleep(.05)
        endpoint='http://127.0.0.1:'+port.read_text().split()[0]
        with sync_playwright() as pw:
            b=pw.chromium.connect_over_cdp(endpoint)
            page=b.contexts[0].pages[0]
            page.set_content((HERE/'receiver.html').read_text())
            page.wait_for_function('()=>typeof look==="function"', timeout=3000)
            page.browser_pid=p.pid
            yield endpoint,page,b.version
    finally:
        os.killpg(p.pid,signal.SIGCONT)
        p.terminate()
        p.wait(10)

